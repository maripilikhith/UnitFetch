"""Chrome-launched local engine: native messages carry metadata, never video bytes."""
import concurrent.futures,json,os,shutil,subprocess,sys,threading,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CONFIG=json.loads((ROOT/'helper/config.json').read_text(encoding='utf-8'))
os.environ['PATH']=str(Path(CONFIG['node']).parent)+os.pathsep+os.environ.get('PATH','')
os.environ['UNIFETCH_STATE']=str(ROOT/'helper/state/media')
sys.path.insert(0,str(ROOT/'server'))
import app as engine
from host import read_message,emit,default_download_dir
from media import clean_error,safe_name
STATE=ROOT/'helper/state';STATE.mkdir(exist_ok=True)
RECORDS=STATE/'native-jobs.json';LOCK=threading.RLock();CLOSED=threading.Event();MAPPINGS={}
try:JOBS=json.loads(RECORDS.read_text(encoding='utf-8'))
except (OSError,ValueError):JOBS={}
for job in JOBS.values():
    if job['status'] in ('queued','downloading','processing'):job.update(status='interrupted',error='Chrome closed before this download finished.')
OUTPUT=default_download_dir()
def persist():
    with LOCK:
        completed=sorted((j for j in JOBS.values() if j['status'] not in ('queued','downloading','processing')),key=lambda j:j['createdAt'],reverse=True)[100:]
        for job in completed:JOBS.pop(job['id'],None)
        temporary=RECORDS.with_suffix('.tmp');temporary.write_text(json.dumps(JOBS,ensure_ascii=False),encoding='utf-8');temporary.replace(RECORDS)
def public(job):return {k:v for k,v in job.items() if not k.startswith('_')}
def update(identifier,**values):
    with LOCK:JOBS[identifier].update(values);persist();job=public(JOBS[identifier])
    if not CLOSED.is_set():emit({'event':'job','job':job})
def follow(identifier,server_id):
    job=engine.JOBS[server_id]
    previous=None
    try:
        while job['status'] not in ('ready','failed','cancelled'):
            state={key:job.get(key) for key in ('status','bytes','totalBytes','remainingBytes','totalEstimated','progress','speed','eta','tracksComplete','trackCount')}
            if state!=previous:update(identifier,**state);previous=state
            if CLOSED.wait(.5):engine.command('cancel',{'id':server_id})
        if job['status']!='ready':
            update(identifier,status=job['status'],error=job.get('error'),progress=None);return
        if job['cancel'] or CLOSED.is_set():update(identifier,status='cancelled');return
        OUTPUT.mkdir(parents=True,exist_ok=True)
        filename=safe_name(JOBS[identifier]['title'])+'-'+identifier[:8]+'.'+job['ext'];destination=OUTPUT/filename
        if destination.exists():raise ValueError('The destination already exists.')
        shutil.move(str(job['file']),destination)
        update(identifier,status='complete',filename=filename,_path=str(destination),bytes=destination.stat().st_size,totalBytes=destination.stat().st_size,remainingBytes=0,totalEstimated=False,progress=100,speed=None,eta=None,error=None)
    except Exception as error:update(identifier,status='failed',error=clean_error(error))
    finally:MAPPINGS.pop(identifier,None)
def command(action,payload):
    if action=='ping':return {'version':'4.0.1','mode':'native','downloadDirectory':str(OUTPUT),'activeIds':list(MAPPINGS),'jobs':[public(j) for j in JOBS.values()]}
    if action in ('inspect','has_preview'):return engine.command(action,payload)
    if action=='download':
        import uuid
        identifier=str(uuid.UUID(payload['id']))
        if identifier in JOBS:raise ValueError('Download already exists.')
        preview=engine.PREVIEWS.get(payload.get('token'))
        if not preview:raise ValueError('Find the video again; this preview expired.')
        started=engine.command('download',payload);MAPPINGS[identifier]=started['id']
        with LOCK:
            JOBS[identifier]={'id':identifier,'status':'queued','provider':'youtube','title':preview['video']['title'],'createdAt':int(time.time()*1000)};persist()
        threading.Thread(target=follow,args=(identifier,started['id']),daemon=True).start();return {'started':True}
    if action=='cancel':
        server_id=MAPPINGS.get(payload['id'])
        if server_id:engine.command('cancel',{'id':server_id})
        return {}
    if action=='release':return {}
    if action=='reveal':
        job=JOBS.get(payload['id'],{});path=Path(job.get('_path','')).resolve()
        if job.get('status')!='complete' or path.parent!=OUTPUT.resolve() or not path.is_file():raise ValueError('The completed file was moved or deleted.')
        if sys.platform=='darwin':subprocess.Popen(['/usr/bin/open','-R',str(path)])
        elif os.name=='nt':subprocess.Popen(['explorer.exe','/select,',str(path)],creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        return {}
    if action=='clear_history':
        with LOCK:
            for identifier in list(JOBS):
                if identifier not in MAPPINGS:del JOBS[identifier]
            persist()
        return {}
    raise ValueError('Unknown helper action.')
def dispatch(message):
    request_id=message.get('requestId')
    if not isinstance(request_id,str) or len(request_id)>100:return
    try:result={'requestId':request_id,'ok':True,'data':command(message.get('action'),message.get('payload',{}))}
    except Exception as error:result={'requestId':request_id,'ok':False,'error':clean_error(error)}
    if not CLOSED.is_set():emit(result)
def main():
    if os.name=='nt':
        import msvcrt
        msvcrt.setmode(sys.stdin.fileno(),os.O_BINARY);msvcrt.setmode(sys.stdout.fileno(),os.O_BINARY)
    allowed=json.loads((ROOT/'helper/com.unifetch.downloader.json').read_text(encoding='utf-8'))['allowed_origins']
    if len(sys.argv)<2 or sys.argv[1] not in allowed:return 1
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        try:
            while True:
                message=read_message(sys.stdin.buffer)
                if message is None:break
                pool.submit(dispatch,message)
        finally:
            CLOSED.set()
            for server_id in list(MAPPINGS.values()):
                try:engine.command('cancel',{'id':server_id})
                except Exception:pass
    return 0
if __name__=='__main__':raise SystemExit(main())

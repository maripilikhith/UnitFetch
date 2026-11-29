"""Authenticated, single-download service. No arbitrary URL/file/proxy endpoints."""
import hmac,json,os,secrets,shutil,subprocess,sys,threading,time,uuid
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.tools/server-vendor'));sys.path.insert(0,str(ROOT/'helper'))
import yt_dlp
from media import youtube_url,shape_video,clean_error,safe_name
from progress import track_sizes
STATE=Path(os.environ.get('UNIFETCH_STATE',str(ROOT/'.tools/service-state'))).resolve();STATE.mkdir(parents=True,exist_ok=True)
KEY_FILE=STATE/'access-key.txt'
if not KEY_FILE.exists():KEY_FILE.write_text(secrets.token_urlsafe(32))
KEY=os.environ.get('UNIFETCH_API_KEY') or KEY_FILE.read_text().strip()
LOCK=threading.Lock();JOBS={};PREVIEWS={};BUSY=False
class Log:
    def debug(self,*args):pass
    def warning(self,*args):pass
    def error(self,*args):pass
def options():return {'js_runtimes':{'node':{'path':shutil.which('node')}},'noplaylist':True,'socket_timeout':20,'retries':1,'logger':Log()}
def service_video(info):
    info={**info,'formats':[f for f in info.get('formats',[]) if f.get('protocol') in ('https','http_dash_segments')]}
    return shape_video(info)
def public(job):return {k:v for k,v in job.items() if k not in ('process','directory','file','cancel')}
def stop_process(process):
    if process.poll() is not None:return
    if os.name=='nt':
        # Python virtual-environment launchers can have a child interpreter.
        subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    else:process.kill()
def execute(job,preview,choice):
    global BUSY
    directory=STATE/job['id'];job['directory']=directory
    try:
        directory.mkdir()
        job['status']='downloading'
        args=[sys.executable,str(ROOT/'server/worker.py'),preview['url'],choice['selector'],str(directory),json.dumps(choice.get('tracks',[]))]
        process=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));job['process']=process
        timer=threading.Timer(600,stop_process,args=(process,));timer.start()
        try:
            for line in process.stdout:
                if job['cancel']:stop_process(process);break
                try:job.update(json.loads(line))
                except ValueError:pass
            code=process.wait()
        finally:timer.cancel()
        if job['cancel']:job['status']='cancelled';return
        if code:raise RuntimeError(job.get('error') or 'The download engine failed. Try finding the video again.')
        files=[p for p in directory.iterdir() if p.suffix in ('.mp4','.m4a','.webm')]
        if not files or sum(p.stat().st_size for p in files)>256*1024*1024:raise RuntimeError('No complete file within the 256 MiB limit.')
        selectors=choice['selector'].split('+');ordered=[]
        for selector in selectors:
            match=next((p for p in files if p.name.startswith(selector+'.')),None)
            if not match:raise RuntimeError('A required video or audio track was not downloaded.')
            ordered.append(match)
        job.update(status='processing',speed=None,eta=None,progress=100,remainingBytes=0);output=directory/('complete.'+choice['ext'])
        process=subprocess.Popen([shutil.which('node'),str(ROOT/'server/remux.mjs'),str(ordered[0]),str(ordered[-1]),str(output),choice['ext']],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));job['process']=process
        result,detail=process.communicate(timeout=120)
        if job['cancel']:job['status']='cancelled';return
        if process.returncode:raise RuntimeError('The selected tracks could not be merged. Choose another format.')
        measured=json.loads(result.strip().splitlines()[-1]);expected=preview['video'].get('duration') or 0
        if expected and measured['duration']<expected-max(2,expected*.02):raise RuntimeError('The source ended early; no partial file was saved.')
        job.update(status='ready',bytes=output.stat().st_size,ext=choice['ext'],file=output,filename=safe_name(preview['video']['title'])+'.'+choice['ext'])
    except Exception as error:job.update(status='cancelled' if job['cancel'] else 'failed',error=clean_error(error))
    finally:
        process=job.pop('process',None)
        if process and process.poll() is None:stop_process(process);process.wait()
        for file in directory.iterdir() if directory.exists() else []:
            if file!=job.get('file'):file.unlink(missing_ok=True)
        with LOCK:BUSY=False
def command(action,payload):
    global BUSY
    if action=='ping':return {'version':'4.0.1','mode':'service','engine':yt_dlp.version.__version__}
    if action=='inspect':
        url=youtube_url(payload.get('url'))
        with LOCK:
            if BUSY:raise ValueError('Wait for the current server download to finish.')
            BUSY=True
        try:
            with yt_dlp.YoutubeDL(options()) as ydl:info=ydl.extract_info(url,download=False)
            # HLS may contain MPEG-TS despite an .mp4 extension; this merger accepts ISO BMFF/WebM.
            video,selectors=service_video(info);token=secrets.token_urlsafe(24)
            video.update(engineToken=token,provider='youtube',url=url)
            formats={f['id']:{'selector':selectors[f['id']],'ext':f['ext'],'tracks':track_sizes(info.get('formats',[]),selectors[f['id']])} for f in video['formats'] if not f.get('filesize') or f['filesize']<=256*1024*1024}
            video['formats']=[f for f in video['formats'] if f['id'] in formats]
            if not formats:raise ValueError('No format fits the 256 MiB limit.')
            with LOCK:
                for key in list(PREVIEWS):
                    if PREVIEWS[key]['expires']<time.time():del PREVIEWS[key]
                if len(PREVIEWS)>=10:del PREVIEWS[next(iter(PREVIEWS))]
                PREVIEWS[token]={'url':url,'video':video,'formats':formats,'expires':time.time()+900}
            return video
        finally:
            with LOCK:BUSY=False
    if action=='has_preview':return {'valid':PREVIEWS.get(payload.get('token'),{}).get('expires',0)>time.time()}
    if action=='download':
        with LOCK:
            if BUSY:raise ValueError('One service download can run at a time.')
            preview=PREVIEWS.get(payload.get('token'))
            if not preview or preview['expires']<time.time():raise ValueError('Find the video again; the preview expired.')
            choice=preview['formats'].get(payload.get('formatId'))
            if not choice:raise ValueError('Choose an available format.')
            BUSY=True;identifier=str(uuid.uuid4());job={'id':identifier,'status':'queued','createdAt':time.time(),'cancel':False};JOBS[identifier]=job
        threading.Thread(target=execute,args=(job,preview,choice),daemon=True).start();return public(job)
    job=JOBS.get(payload.get('id'))
    if not job:raise ValueError('Unknown service download.')
    if action=='state':return public(job)
    if action=='cancel':
        job['cancel']=True
        if job.get('process'):stop_process(job['process'])
        return {'ok':True}
    raise ValueError('Unknown service action.')
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def headers_common(self):
        origin=self.headers.get('Origin','')
        if origin=='chrome-extension://dglchdhjnkgalbimblbbpgbmofaicngj':self.send_header('Access-Control-Allow-Origin',origin)
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
    def json(self,status,value):
        data=json.dumps(value).encode();self.send_response(status);self.headers_common();self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    def authorized(self):return hmac.compare_digest(self.headers.get('Authorization','').encode(),('Bearer '+KEY).encode())
    def do_OPTIONS(self):
        self.send_response(204);self.headers_common();self.send_header('Access-Control-Allow-Headers','Authorization, Content-Type');self.send_header('Access-Control-Allow-Methods','GET, POST, OPTIONS');self.end_headers()
    def do_POST(self):
        self.connection.settimeout(15)
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=16384:return self.json(413,{'ok':False,'error':'Invalid request size.'})
            raw=self.rfile.read(length)
        except (ValueError,TimeoutError):return self.json(400,{'ok':False,'error':'Invalid request.'})
        if not self.authorized():return self.json(401,{'ok':False,'error':'Invalid service access key.'})
        if self.path!='/rpc':return self.json(404,{'ok':False,'error':'Not found.'})
        try:
            message=json.loads(raw);result=command(message['action'],message.get('payload',{}));self.json(200,{'ok':True,'data':result})
        except Exception as error:self.json(400,{'ok':False,'error':clean_error(error)})
    def do_GET(self):
        assets={'/':'index.html','/app.js':'app.js','/style.css':'style.css'}
        if self.path in assets:
            name=assets[self.path];data=(ROOT/'server/web'/name).read_bytes()
            self.send_response(200);self.headers_common()
            self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Type',{'html':'text/html; charset=utf-8','js':'text/javascript; charset=utf-8','css':'text/css; charset=utf-8'}[name.split('.')[-1]])
            self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data);return
        if self.path=='/health':return self.json(200,{'service':'UniFetch','version':'4.0.1'})
        if not self.authorized():return self.json(401,{'ok':False,'error':'Invalid service access key.'})
        identifier=self.path.removeprefix('/file/');job=JOBS.get(identifier)
        if not self.path.startswith('/file/') or not job or job['status']!='ready':return self.json(404,{'ok':False,'error':'File unavailable.'})
        file=job['file'];self.send_response(200);self.headers_common();self.send_header('Content-Type','video/'+job['ext']);self.send_header('Content-Length',str(file.stat().st_size));self.end_headers()
        try:
            with file.open('rb') as source:shutil.copyfileobj(source,self.wfile)
        except (BrokenPipeError,ConnectionResetError):pass
def cleanup():
    while True:
        time.sleep(60)
        with LOCK:
            for identifier,job in list(JOBS.items()):
                if job['status'] in ('ready','failed','cancelled') and time.time()-job['createdAt']>1800:
                    directory=job.get('directory')
                    if directory and directory.parent==STATE:shutil.rmtree(directory,ignore_errors=True)
                    del JOBS[identifier]
if __name__=='__main__':
    threading.Thread(target=cleanup,daemon=True).start()
    print('UniFetch service listening on 127.0.0.1:8765; access key stored in '+str(KEY_FILE),flush=True)
    ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()

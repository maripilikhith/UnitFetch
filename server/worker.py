import json,sys,shutil,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.tools/server-vendor'))
import yt_dlp
url,selector,directory=sys.argv[1:]
start=time.monotonic();last=0;received={}
def progress(data):
    global last
    if time.monotonic()-start>600:raise RuntimeError('Download exceeded ten minutes.')
    received[data.get('filename','track')]=data.get('downloaded_bytes',0)
    total=sum(received.values())
    if total>256*1024*1024:raise RuntimeError('Download exceeds the 256 MiB limit.')
    if time.monotonic()-last>1:
        last=time.monotonic();print(json.dumps({'bytes':total,'progress':None,'speed':data.get('speed'),'eta':data.get('eta')}),flush=True)
class Log:
    def debug(self,*args):pass
    def warning(self,*args):pass
    def error(self,*args):pass
try:
    with yt_dlp.YoutubeDL({'js_runtimes':{'node':{'path':shutil.which('node')}},'format':selector.replace('+',','),'outtmpl':str(Path(directory)/'%(format_id)s.%(ext)s'),'noplaylist':True,'socket_timeout':20,'retries':1,'fragment_retries':2,'concurrent_fragment_downloads':4,'logger':Log(),'progress_hooks':[progress],'max_filesize':256*1024*1024}) as ydl:
        ydl.download([url])
except Exception as error:
    sys.path.insert(0,str(ROOT/'helper'));from media import clean_error
    print(json.dumps({'error':clean_error(error)}),flush=True);sys.exit(1)

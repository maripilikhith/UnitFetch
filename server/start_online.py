"""Run the local engine behind a temporary HTTPS tunnel; no hosting account needed."""
import argparse,hashlib,json,os,re,shutil,subprocess,sys,time,urllib.request,webbrowser
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
STATE=ROOT/'.tools/service-state';STATE.mkdir(parents=True,exist_ok=True)
FLAGS=getattr(subprocess,'CREATE_NO_WINDOW',0)
def tunnel_command(provider):
    if provider=='localhost':
        if not shutil.which('ssh'):raise RuntimeError('Enable the OpenSSH Client first.')
        return ['ssh','-T','-o','ServerAliveInterval=20','-o','ServerAliveCountMax=3','-o','ExitOnForwardFailure=yes','-o','StrictHostKeyChecking=accept-new','-o','UserKnownHostsFile='+str(ROOT/'.tools/tunnel-known-hosts'),'-R','80:127.0.0.1:8765','nokey@localhost.run']
    executable=shutil.which('cloudflared')
    if not executable:
        if os.name!='nt':raise RuntimeError('Install cloudflared, then restart the launcher.')
        executable=ROOT/'.tools/cloudflared.exe'
        if not executable.exists():
            print('Downloading the official Cloudflare tunnel client...',flush=True)
            urllib.request.urlretrieve('https://github.com/cloudflare/cloudflared/releases/download/2026.11.2/cloudflared-windows-amd64.exe',executable)
        expected='555b46c85582461d189cac30d14ad05480d612613801be9f110b8ce08c5b2113'
        if hashlib.sha256(executable.read_bytes()).hexdigest()!=expected:raise RuntimeError('Tunnel client checksum mismatch; remove .tools/cloudflared.exe and retry.')
    return [str(executable),'tunnel','--no-autoupdate','--protocol','http2','--url','http://127.0.0.1:8765']
def healthy():
    try:
        with urllib.request.urlopen('http://127.0.0.1:8765/health',timeout=3) as response:return json.load(response).get('service')=='UniFetch'
    except Exception:return False
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--no-open',action='store_true');parser.add_argument('--provider',choices=['cloudflare','localhost'],default='cloudflare');args=parser.parse_args()
    if not shutil.which('node'):raise SystemExit('Install Node.js 22+, then try again.')
    tunnel_args=tunnel_command(args.provider)
    if not (ROOT/'.tools/server-vendor/yt_dlp').exists():
        subprocess.run([sys.executable,'-m','pip','install','--target',str(ROOT/'.tools/server-vendor'),'-r',str(ROOT/'server/requirements.txt')],check=True)
    service=None;tunnel=None;opened=False
    try:
        if not healthy():
            log=(ROOT/'.tools/service.log').open('ab')
            service=subprocess.Popen([sys.executable,str(ROOT/'server/app.py')],cwd=ROOT,stdout=log,stderr=log,creationflags=FLAGS)
            for _ in range(30):
                if healthy():break
                if service.poll() is not None:raise RuntimeError('Service failed. See .tools/service.log.')
                time.sleep(1)
            if not healthy():raise RuntimeError('Service did not start.')
        key=(STATE/'access-key.txt').read_text().strip()
        while True:
            tunnel=subprocess.Popen(tunnel_args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',creationflags=FLAGS)
            for line in tunnel.stdout:
                match=re.search(r'https://[a-z0-9-]+\.(?:trycloudflare\.com|app\.lhr\.life|lhr\.life|localhost\.run)',line)
                if not match:continue
                if match.group(0)=='https://admin.localhost.run':continue
                url=match.group(0);private=url+'/#key='+key
                (STATE/'online-url.txt').write_text(url,encoding='utf-8')
                (ROOT/'UniFetch/service-config.json').write_text(json.dumps({'url':url,'key':key}),encoding='utf-8')
                # Local-only convenience link. Never include it or the access key in a release.
                (STATE/'Open UniFetch.html').write_text('<!doctype html><meta charset="utf-8"><title>Open UniFetch</title><a href="'+private+'">Open your private UniFetch page</a>',encoding='utf-8')
                print('UniFetch is online: '+url+' (temporary; keep this service running)',flush=True)
                if not args.no_open and not opened:webbrowser.open(private);opened=True
            tunnel.wait();print('Tunnel disconnected; reconnecting in 5 seconds. The address may change.',flush=True);time.sleep(5)
    except KeyboardInterrupt:pass
    finally:
        for process in (tunnel,service):
            if process and process.poll() is None:process.terminate();process.wait(timeout=10)
if __name__=='__main__':main()

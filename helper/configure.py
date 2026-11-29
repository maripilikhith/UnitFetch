"""Install the pinned Node runtime and register the current user's native helper."""
import hashlib,json,os,platform,shutil,subprocess,sys,tarfile,urllib.request,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
VERSION='22.23.5'
def install_node():
    existing=shutil.which('node')
    if existing:
        check=subprocess.run([existing,'--version'],capture_output=True,text=True)
        if check.returncode==0 and int(check.stdout.strip().lstrip('v').split('.')[0])>=22:
            return Path(existing).resolve()
    machine=platform.machine().lower()
    target=('win-arm64' if machine in ('arm64','aarch64') else 'win-x64') if os.name=='nt' else ('darwin-arm64' if machine in ('arm64','aarch64') else 'darwin-x64')
    name=f'node-v{VERSION}-{target}';suffix='.zip' if os.name=='nt' else '.tar.gz'
    runtime=ROOT/'.tools/runtime';runtime.mkdir(parents=True,exist_ok=True)
    executable=runtime/name/('node.exe' if os.name=='nt' else 'bin/node')
    if not executable.exists():
        base=f'https://nodejs.org/dist/v{VERSION}/'
        sums=urllib.request.urlopen(base+'SHASUMS256.txt',timeout=60).read().decode()
        expected=next(line.split()[0] for line in sums.splitlines() if line.split()[-1]==name+suffix)
        archive=runtime/(name+suffix);print('Downloading official Node.js runtime...',flush=True)
        urllib.request.urlretrieve(base+name+suffix,archive)
        if hashlib.sha256(archive.read_bytes()).hexdigest()!=expected:raise RuntimeError('Node checksum mismatch.')
        if suffix=='.zip':
            with zipfile.ZipFile(archive) as zipped:
                for member in zipped.namelist():
                    if not (runtime/member).resolve().is_relative_to(runtime.resolve()):raise ValueError('Invalid archive path')
                zipped.extractall(runtime)
        else:
            with tarfile.open(archive) as zipped:zipped.extractall(runtime,filter='data')
    subprocess.run([str(executable),'--version'],check=True)
    return executable
if __name__=='__main__':
    node=install_node()
    (ROOT/'helper/config.json').write_text(json.dumps({'node':str(node),'python':sys.executable}),encoding='utf-8')
    import register
    register.register()

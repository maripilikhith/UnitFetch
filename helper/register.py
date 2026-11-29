"""Register only the current user's UniFetch native host; no administrator rights."""
import base64
import hashlib
import json
from pathlib import Path
import sys
import os
import shlex
import shutil
if os.name=='nt': import winreg

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT.parent / 'UniFetch' / 'manifest.json'
KEYS = [r'Software\Google\Chrome\NativeMessagingHosts\com.unifetch.downloader',r'Software\Google\ChromeForTesting\NativeMessagingHosts\com.unifetch.downloader',r'Software\Chromium\NativeMessagingHosts\com.unifetch.downloader']

def extension_id(key):
    digest=hashlib.sha256(base64.b64decode(key)).hexdigest()[:32]
    return ''.join(chr(ord('a')+int(c,16)) for c in digest)

def register():
    config=json.loads(MANIFEST.read_text(encoding='utf-8'));identifier=extension_id(config['key'])
    if os.name=='nt':
        launcher=ROOT/'host.bat';launcher.write_text(f'@echo off\n"{sys.executable}" -u "%~dp0native_host.py" %*\n',encoding='utf-8')
    else:
        launcher=ROOT/'host.sh';launcher.write_text('#!/bin/sh\nexec '+shlex.quote(sys.executable)+' -u '+shlex.quote(str(ROOT/'native_host.py'))+' "$@"\n',encoding='utf-8');launcher.chmod(0o755)
    native_manifest=ROOT/'com.unifetch.downloader.json'
    native_manifest.write_text(json.dumps({'name':'com.unifetch.downloader','description':'UniFetch local video download helper','path':str(launcher),'type':'stdio','allowed_origins':[f'chrome-extension://{identifier}/']},indent=2),encoding='utf-8')
    if os.name=='nt':
        for registry_path in KEYS:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER,registry_path) as key: winreg.SetValueEx(key,'',0,winreg.REG_SZ,str(native_manifest))
    elif sys.platform=='darwin':
        for folder in ('Google/Chrome','Google/Chrome for Testing','Chromium'):
            target=Path.home()/'Library/Application Support'/folder/'NativeMessagingHosts'/native_manifest.name
            target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(native_manifest,target)
    else:raise RuntimeError('This installer supports Windows and macOS.')
    print(f'Registered UniFetch helper for extension {identifier}');print(f'Load unpacked: {MANIFEST.parent}')

def unregister():
    target=str(ROOT/'com.unifetch.downloader.json')
    if os.name!='nt':
        for folder in ('Google/Chrome','Google/Chrome for Testing','Chromium'):
            manifest=Path.home()/'Library/Application Support'/folder/'NativeMessagingHosts/com.unifetch.downloader.json'
            if manifest.exists() and json.loads(manifest.read_text(encoding='utf-8')).get('path')==str(ROOT/'host.sh'):manifest.unlink()
        print('Helper registration removed. Downloaded videos were kept.');return
    for registry_path in KEYS:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,registry_path) as key: current=winreg.QueryValueEx(key,'')[0]
            if current==target: winreg.DeleteKey(winreg.HKEY_CURRENT_USER,registry_path)
        except FileNotFoundError: pass
    print('UniFetch helper registration removed. Downloaded videos were kept.')

if __name__=='__main__':
    unregister() if '--uninstall' in sys.argv else register()

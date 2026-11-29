import {readFile,readdir,mkdir,writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import {zipSync,unzipSync} from 'fflate';
import assert from 'node:assert/strict';
const manifest=JSON.parse(await readFile('UniFetch/manifest.json','utf8'));
const prefix=`UniFetch-v${manifest.version}`,files={};
async function collect(dir){for(const entry of await readdir(dir,{withFileTypes:true})){
 if(['tests','__pycache__','service-config.json'].includes(entry.name))continue;
 const path=join(dir,entry.name);if(entry.isDirectory())await collect(path);else files[`${prefix}/${path.replaceAll('\\','/')}`]=new Uint8Array(await readFile(path));
}}
await collect('UniFetch');
for(const path of ['Setup Windows.cmd','Setup Mac.command','Uninstall helper.cmd','Uninstall Mac.command','README.md','helper/setup-windows.ps1','helper/configure.py','helper/register.py','helper/native_host.py','helper/host.py','helper/media.py','helper/version.py','server/app.py','server/worker.py','server/progress.py','server/remux.mjs','server/requirements.txt']){
 const raw=await readFile(path);
 const bytes=path.endsWith('.command')?new TextEncoder().encode(raw.toString('utf8').replaceAll('\r\n','\n')):new Uint8Array(raw);
 files[`${prefix}/${path}`]=path.endsWith('.command')?[bytes,{os:3,attrs:0o100755<<16}]:bytes;
}
const zip=zipSync(files,{level:9}),unpacked=unzipSync(zip);
assert(unpacked[`${prefix}/UniFetch/manifest.json`]);assert(unpacked[`${prefix}/Setup Mac.command`]);
assert(!Object.keys(unpacked).some(name=>/\/(?:service-config|config)\.json$|access-key|\/state\/|\/\.tools\/|\/host\.(?:bat|sh)$|node_modules/.test(name)));
await mkdir('dist',{recursive:true});const name=`${prefix}-Windows-Mac.zip`;
await writeFile(`dist/${name}`,zip);await writeFile(`dist/${name}.sha256`,`${createHash('sha256').update(zip).digest('hex')}  ${name}\n`);
console.log(`Created dist/${name}, ${zip.length} bytes; verified no private config or runtime state.`);

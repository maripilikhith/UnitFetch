const $=id=>document.getElementById(id);
let key='',video,jobId,objectUrl,busy=false;
const status=(text,error=false)=>{$('status').textContent=text;$('status').classList.toggle('error',error);};
async function rpc(action,payload={}){
 const response=await fetch('/rpc',{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+key},body:JSON.stringify({action,payload}),signal:AbortSignal.timeout(120000)});
 const body=await response.json();if(!body.ok)throw Error(body.error||'Service request failed.');return body.data;
}
async function connect(){try{key=$('key').value.trim();await rpc('ping');$('connect').hidden=true;$('find').hidden=false;$('key').value='';status('Connected. Paste a video link to begin.');$('connection').textContent='● Download service connected';}catch(error){status(error.message,true);}}
$('connect').onsubmit=event=>{event.preventDefault();void connect();};
// Private launch links carry the key in the fragment; it is never sent in an HTTP URL.
if(location.hash){$('key').value=new URLSearchParams(location.hash.slice(1)).get('key')||'';history.replaceState(null,'',location.pathname);if($('key').value)void connect();}
$('find').onsubmit=async event=>{
 event.preventDefault();if(busy)return;busy=true;$('find-button').disabled=true;$('result').hidden=true;$('save').hidden=true;
 if(objectUrl){URL.revokeObjectURL(objectUrl);objectUrl=null;}status('Finding available video formats…');
 try{video=await rpc('inspect',{url:$('url').value});$('title').textContent=video.title;$('details').textContent=video.author+' · '+Math.round(video.duration||0)+' seconds';
 $('quality').replaceChildren(...video.formats.map(format=>{const option=document.createElement('option');option.value=format.id;option.textContent=format.label;return option;}));
 const preferred=video.formats.find(f=>f.id==='720-mp4');if(preferred)$('quality').value=preferred.id;$('result').hidden=false;status('Choose a format to download.');
 }catch(error){status(error.message,true);}finally{busy=false;$('find-button').disabled=false;}
};
$('download').onclick=async()=>{
 if(busy||!video)return;busy=true;$('download').disabled=true;$('find-button').disabled=true;$('quality').disabled=true;$('save').hidden=true;
 try{
  const job=await rpc('download',{token:video.engineToken,formatId:$('quality').value});jobId=job.id;$('cancel').hidden=false;
  for(;;){const current=await rpc('state',{id:jobId});
   if(current.status==='failed')throw Error(current.error||'Download failed.');
   if(current.status==='cancelled'){status('Download cancelled.');break;}
   if(current.status==='ready'){
    status('Receiving completed video…');$('cancel').hidden=true;
    const response=await fetch('/file/'+jobId,{headers:{Authorization:'Bearer '+key},signal:AbortSignal.timeout(1200000)});
    if(!response.ok)throw Error('The completed file is no longer available.');
    const expected=Number(response.headers.get('content-length')),parts=[];let received=0;
    const reader=response.body.getReader();
    try{for(;;){const {done,value}=await reader.read();if(done)break;received+=value.length;if(received>270*1048576)throw Error('File exceeds the transfer limit.');parts.push(value);status('Receiving video · '+(received/1048576).toFixed(1)+' MiB'+(expected?' / '+(expected/1048576).toFixed(1)+' MiB':''));}}finally{await reader.cancel();}
    if(!received||(expected&&received!==expected))throw Error('The transfer ended early. Please retry.');
    const blob=new Blob(parts,{type:'video/'+current.ext});if(objectUrl)URL.revokeObjectURL(objectUrl);objectUrl=URL.createObjectURL(blob);
    $('save').href=objectUrl;$('save').download=current.filename;$('save').hidden=false;$('save').click();status('Ready. If your download did not start, use “Save completed video”.');break;
   }
   status(current.status==='processing'?'Combining video and audio…':'Downloading'+(current.bytes?' · '+(current.bytes/1048576).toFixed(1)+' MiB received':'…'));
   await new Promise(resolve=>setTimeout(resolve,1500));
  }
 }catch(error){status(error.message,true);if(jobId)await rpc('cancel',{id:jobId}).catch(()=>{});}
 finally{jobId=null;busy=false;$('download').disabled=false;$('find-button').disabled=false;$('quality').disabled=false;$('cancel').hidden=true;}
};
$('cancel').onclick=async()=>{if(jobId){await rpc('cancel',{id:jobId}).catch(error=>status(error.message,true));}};

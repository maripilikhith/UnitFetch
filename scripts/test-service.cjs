const fs=require('node:fs'),path=require('node:path');
module.exports=async function(){
 const root=path.resolve('.tools/native-fixture-'+Date.now()+'-'+Math.random().toString(16).slice(2));fs.cpSync('UniFetch',root,{recursive:true});
 const file=path.join(root,'background/browser-client.js');
 const mock=`
// Test-only native port substitute: exercises the production request/event bridge.
chrome.runtime.connectNative=()=>{
 const listeners=[],jobs=new Map();
 const emit=value=>listeners.forEach(fn=>fn(value));
 return {onMessage:{addListener:fn=>listeners.push(fn)},onDisconnect:{addListener:()=>{}},postMessage(message){
  queueMicrotask(()=>{const {action,payload={}}=message;let data={};
  if(action==='ping')data={version:'4.0.1',mode:'native',activeIds:[...jobs].filter(([,j])=>j.status==='downloading').map(([id])=>id),jobs:[...jobs.values()]};
  else if(action==='has_preview')data={valid:true};
  else if(action==='inspect'){const id=new URL(payload.url).searchParams.get('v'),ext=id==='testWebm001'?'webm':'mp4';data={id,title:'Fixture '+id,engineToken:id,provider:'youtube',hostname:'youtube.com',duration:3,formats:[{id:'180-'+ext,ext,height:180,label:'180p'}]};}
  else if(action==='download'){
   const job={id:payload.id,status:'downloading',provider:'youtube'};jobs.set(job.id,job);data={started:true};
   setTimeout(()=>{if(job.status==='cancelled')return;Object.assign(job,{status:payload.token==='testFail001'?'failed':'complete',bytes:120000,filename:'fixture.mp4',error:payload.token==='testFail001'?'Fixture failure':null});emit({event:'job',job});},payload.token==='testSlow001'?3000:50);
  }else if(action==='cancel'){const job=jobs.get(payload.id);if(job){job.status='cancelled';emit({event:'job',job});}}
  emit({requestId:message.requestId,ok:true,data});});
 }};
};
`;
 fs.writeFileSync(file,mock+fs.readFileSync(file,'utf8'));
 return {root,close:()=>{}};
};

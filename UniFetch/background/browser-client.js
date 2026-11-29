import {history,updateHistory,isActive} from '../storage/history-manager.js';
let port;const pending=new Map();
function connect(){
 if(port)return port;
 port=chrome.runtime.connectNative('com.unifetch.downloader');
 port.onMessage.addListener(message=>{
  if(message.event==='job'){
   void history().then(list=>{const job=list.find(j=>j.id===message.job.id);if(job)return updateHistory({...job,...message.job},{onlyActive:true});});return;
  }
  const request=pending.get(message.requestId);if(!request)return;pending.delete(message.requestId);clearTimeout(request.timer);
  message.ok?request.resolve(message.data):request.reject(new Error(message.error||'Helper request failed.'));
 });
 port.onDisconnect.addListener(()=>{
  const reason=chrome.runtime.lastError?.message;port=null;
  for(const request of pending.values()){clearTimeout(request.timer);request.reject(new Error('Run Setup Windows.cmd or Setup Mac.command from the downloaded folder, then click Check status. '+(reason||'')));}pending.clear();
  void history().then(async list=>{for(const job of list.filter(j=>j.provider==='youtube'&&isActive(j)&&j.downloadId==null))await updateHistory({...job,status:'interrupted',error:'The local helper disconnected. Find the video again to retry.'},{onlyActive:true});});
 });return port;
}
export async function browserRequest(action,payload={}){
 const data=await new Promise((resolve,reject)=>{
  const requestId=crypto.randomUUID();const timer=setTimeout(()=>{pending.delete(requestId);reject(new Error('The helper took too long to respond.'));},120000);
  pending.set(requestId,{resolve,reject,timer});
  try{connect().postMessage({requestId,action,payload});}catch(error){clearTimeout(timer);pending.delete(requestId);reject(error);}
 });
 if(action==='ping')for(const job of data.jobs||[]){const existing=(await history()).find(j=>j.id===job.id);if(existing)await updateHistory({...existing,...job});}
 return data;
}

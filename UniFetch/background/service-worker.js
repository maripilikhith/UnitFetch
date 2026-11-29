import {handleMessage} from './message-handler.js';
import {updateHistory,history,isActive} from '../storage/history-manager.js';
import {syncDirectDownloads} from '../downloader/direct-download.js';
import {openSidePanel} from './side-panel.js';

chrome.runtime.onMessage.addListener((message,sender,respond)=>{
  if(message?.target==='engine')return;
  if(message?.type==='OPEN_SIDE_PANEL') {
    try {openSidePanel(message,sender).then(()=>respond({ok:true,data:{opened:true}}),error=>respond({ok:false,error:error.message}));}
    catch(error){respond({ok:false,error:error.message});}return true;
  }
  const task=handleMessage(message,sender);
  task.then(data=>respond({ok:true,data}),error=>respond({ok:false,error:error.message}));return true;
});
let syncing=Promise.resolve();
function synchronize() {
  const task=syncing.then(async()=>{
    await syncDirectDownloads();

  });
  syncing=task.catch(()=>{});return task;
}
chrome.downloads.onChanged.addListener(()=>synchronize().catch(()=>{}));
chrome.runtime.onStartup.addListener(async()=>{
  await chrome.storage.session.remove(['candidate','inspection']);
  for(const job of (await history()).filter(j=>j.provider==='youtube'&&isActive(j)&&j.downloadId==null))await updateHistory({...job,status:'interrupted',error:'Chrome restarted. Find the video again to retry.'});
  await synchronize();
});

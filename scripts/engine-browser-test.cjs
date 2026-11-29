const path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
(async()=>{
 const fixture=await require('./test-service.cjs')();
 const context=await chromium.launchPersistentContext(path.resolve(`.tools/profiles/service-${Date.now()}`),{executablePath:process.env.TEST_BROWSER||chromium.executablePath(),headless:true,ignoreDefaultArgs:['--disable-extensions'],acceptDownloads:true,downloadsPath:path.resolve('test-results/engine-downloads'),args:[`--disable-extensions-except=${fixture.root}`,`--load-extension=${fixture.root}`]});
 try {
  let page=await context.newPage();await page.goto('chrome-extension://dglchdhjnkgalbimblbbpgbmofaicngj/popup/popup.html');await page.locator('#connection.ready').waitFor();
  const worker=context.serviceWorkers()[0];
  await page.evaluate(()=>chrome.storage.local.set({settings:{saveAs:false,quality:'best',theme:'light'}}));
  async function begin(id){
   const result=await page.evaluate(url=>chrome.runtime.sendMessage({type:'INSPECT',url}),`https://www.youtube.com/watch?v=${id}`);assert(result.ok,result.error);
   const start=await page.evaluate(v=>chrome.runtime.sendMessage({type:'DOWNLOAD',token:v.token,formatId:v.formats[0].id}),result.data);assert(start.ok,start.error);return start.data.id;
  }
  async function terminal(id){for(let i=0;i<150;i++){const job=await worker.evaluate(async id=>(await chrome.storage.local.get('history')).history.find(j=>j.id===id),id);if(['complete','failed','cancelled'].includes(job?.status))return job;await new Promise(r=>setTimeout(r,100));}throw Error('Job timed out');}
  for(const id of ['testGood001','testWebm001']){const job=await terminal(await begin(id));assert.equal(job.status,'complete',job.error);assert(job.bytes>1000);assert.equal(job.filename,'fixture.mp4');await page.waitForTimeout(200);}
  console.log('PASS: native bridge response/events and MP4/WebM history');
  const failed=await terminal(await begin('testFail001'));assert.equal(failed.status,'failed');assert.equal(failed.downloadId,undefined);
  const slow=await begin('testSlow001');await page.waitForTimeout(200);assert((await page.evaluate(id=>chrome.runtime.sendMessage({type:'CANCEL',id}),slow)).ok);assert.equal((await terminal(slow)).status,'cancelled');await page.waitForTimeout(300);
  console.log('PASS: failures save no file; cancellation remains cancelled');

  const background=await begin('testSlow001');await page.close();assert.equal((await terminal(background)).status,'complete');
  console.log('PASS: native job events survive popup close');
 }finally{await context.close();fixture.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});

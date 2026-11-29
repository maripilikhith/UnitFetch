const path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright');
(async()=>{
 const fixture=await require('./test-service.cjs')();
 const context=await chromium.launchPersistentContext(path.resolve('.tools/profiles/progress-'+Date.now()),{headless:true,executablePath:process.env.TEST_BROWSER||chromium.executablePath(),viewport:{width:360,height:700},ignoreDefaultArgs:['--disable-extensions'],args:['--load-extension='+fixture.root,'--disable-extensions-except='+fixture.root]});
 try{
  const page=await context.newPage();await page.goto('chrome-extension://dglchdhjnkgalbimblbbpgbmofaicngj/popup/popup.html?surface=panel');await page.locator('#connection.ready').waitFor();
  const job={id:'progress-fixture',title:'Video download progress',status:'downloading',provider:'youtube',bytes:85.7*1048576,totalBytes:200*1048576,progress:42.85,speed:3*1048576,eta:38.1,createdAt:Date.now()};
  const set=async update=>{await page.evaluate(job=>chrome.storage.local.set({history:[job]}),{...job,...update});};
  await set({});await page.waitForFunction(()=>document.querySelector('#active-downloads .download-size')?.textContent.includes('200.0 MB'));
  const row=page.locator('#active-downloads .download-row');
  assert.equal(await row.locator('.download-percent').innerText(),'42% downloaded');
  assert.match(await row.innerText(),/114.3 MB/);assert.match(await row.innerText(),/3.0 MB\/s/);assert.match(await row.innerText(),/39 sec/);
  assert.equal(Number(await row.locator('progress').getAttribute('value')),42.85);
  await row.screenshot({path:'test-results/progress-light.png'});
  await page.locator('#theme-toggle').click();await page.waitForFunction(()=>document.documentElement.dataset.theme==='dark');
  await row.screenshot({path:'test-results/progress-dark.png'});
  await page.setViewportSize({width:320,height:700});assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await set({totalBytes:null,progress:null,eta:null,speed:null});await page.waitForFunction(()=>document.querySelector('#active-downloads .download-size')?.textContent.includes('total unknown'));
  assert.equal(await row.locator('progress').getAttribute('value'),null);assert.match(await row.innerText(),/Calculating/);
  await set({status:'processing'});await page.waitForFunction(()=>document.querySelector('#active-downloads .download-percent')?.textContent==='Download finished');
  assert.match(await row.innerText(),/Combining/);assert(!((await row.innerText()).includes('3.0 MB/s')));
  console.log('PASS: percentage, total/remaining size, speed, ETA, unknown totals and merging; light/dark and 320px layout');
 }finally{await context.close();fixture.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});

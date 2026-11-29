const path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright');
(async()=>{
 const root=path.resolve('UniFetch');
 const context=await chromium.launchPersistentContext(path.resolve('.tools/profiles/native-handshake-'+Date.now()),{
  headless:true,executablePath:process.env.TEST_BROWSER||chromium.executablePath(),ignoreDefaultArgs:['--disable-extensions'],
  args:['--load-extension='+root,'--disable-extensions-except='+root]
 });
 try {
  const page=await context.newPage();await page.goto('chrome-extension://dglchdhjnkgalbimblbbpgbmofaicngj/popup/popup.html');
  await page.locator('#connection.ready').waitFor({timeout:90000});
  const response=await page.evaluate(()=>chrome.runtime.sendMessage({type:'CONNECT'}));
  assert.equal(response.ok,true,response.error);assert.equal(response.data.mode,'native');assert.equal(response.data.version,'4.0.0');
  console.log('PASS: real Chrome launched registered local helper on '+process.platform+'/'+process.arch);
 } finally {await context.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});

const path=require('node:path'),assert=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os');
const {chromium}=require('playwright');
(async()=>{
 const root=path.resolve('UniFetch'),profile=path.resolve('.tools/profiles/native-handshake-'+Date.now());
 if(process.platform==='darwin') {
  // On macOS user-level native manifests live inside the chosen user-data directory.
  // Validate the installed default registration, then mirror it into this isolated test profile.
  const installed=path.join(os.homedir(),'Library/Application Support/Google/ChromeForTesting/NativeMessagingHosts/com.unifetch.downloader.json');
  const manifest=JSON.parse(fs.readFileSync(installed,'utf8'));assert.equal(manifest.path,path.resolve('helper/host.sh'));
  fs.mkdirSync(path.join(profile,'NativeMessagingHosts'),{recursive:true});
  fs.copyFileSync(installed,path.join(profile,'NativeMessagingHosts/com.unifetch.downloader.json'));
 }
 const context=await chromium.launchPersistentContext(profile,{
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

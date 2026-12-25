/* Open the actual standalone source demo via file://, without HTTP. */
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {pathToFileURL}=require("node:url");
const {chromium,webkit}=require("playwright");
const [file,engine,shots]=process.argv.slice(2);
if(!file||!["chromium","webkit"].includes(engine)||!shots)throw Error("Usage: FILE ENGINE SHOTS");
(async()=>{
  const browser=await ({chromium,webkit}[engine]).launch();
  try{
    const checks=[];
    fs.mkdirSync(shots,{recursive:true});
    for(const [width,height] of [[390,844],[820,1180],[1180,820]]){
      const context=await browser.newContext({viewport:{width,height},hasTouch:true});
      const page=await context.newPage(), errors=[],remote=[];
      page.on("pageerror",e=>errors.push(String(e)));
      page.on("request",req=>{if(/^https?:/i.test(req.url()))remote.push(req.url());});
      // WebKit rejects local navigation in simulated offline mode. Block all
      // HTTP(S) traffic explicitly instead; retain a real file:// navigation.
      await context.route(/^https?:\/\//i,route=>route.abort());
      await page.goto(pathToFileURL(path.resolve(file)).href);
      assert.match(await page.title(),/3.0 Alpha/);
      assert.equal(await page.locator("#send").isEnabled(),true);
      assert.equal(await page.locator("#micro-panel").count(),0);
      assert.equal(await page.locator("#micro-nav").isVisible(),false);
      await page.getByRole("button",{name:"Hvem lukket?",exact:true}).tap();
      assert.equal(await page.locator(".grounded-answer").last().innerText(),"Svar: Rune");
      await page.locator("#topic").fill("");
      await page.locator("#question").fill("Hva er forskjellen mellom fotosyntese og «Vann og karbondioksid»?");
      await page.locator("#send").tap();
      const compared=page.locator(".response").last();
      assert.equal(await compared.locator(".grounded-answer").innerText(),"To faglige beskrivelser");
      assert.deepEqual(await compared.locator(".source h3").allTextContents(),["Fotosyntese","Vann og karbondioksid"]);
      assert.match(await compared.innerText(),/ikke en bekreftet analyse av forskjellen/);
      await page.locator("#question").fill("Sammenlign fotosyntese og ukjent");
      await page.locator("#send").tap();
      assert.equal(await page.locator(".response").last().locator(".source").count(),0);
      await page.locator("#study-run").tap();
      assert.equal(await page.locator(".study-steps li").count(),3);
      await page.locator("#study-output summary").first().tap();
      assert.equal(await page.locator("#study-output details[open] .source").count(),2);
      const size=await page.evaluate(()=>({w:document.documentElement.clientWidth,s:document.documentElement.scrollWidth}));
      assert.ok(size.s<=size.w+1,"Horizontal overflow");
      assert.deepEqual(errors,[]);
      assert.deepEqual(remote,[]);
      await page.screenshot({path:path.join(shots,"offline-"+engine+"-"+width+"x"+height+".png"),fullPage:true});
      await context.close();
      checks.push({width,height,file_url:true,http_blocked:true,grounded:true,study:true,no_external_requests:true});
    }
    fs.writeFileSync(path.join(shots,"offline-report.json"),JSON.stringify({engine,checks},null,2)+"\n");
    console.log(JSON.stringify({engine,checks}));
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

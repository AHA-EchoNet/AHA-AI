/* Actual built site, including the Web Worker, exercised in Chromium and WebKit. */
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const http=require("node:http");
const crypto=require("node:crypto");
const {chromium,webkit}=require("playwright");
const [site,engine,shots]=process.argv.slice(2);
if(!site||!["chromium","webkit"].includes(engine)||!shots)throw Error("Usage: SITE ENGINE SCREENSHOT_DIR");
const dir=path.resolve(site);
const files={"index.html":"text/html","style.css":"text/css","app.js":"text/javascript",
             "search.js":"text/javascript","data.js":"text/javascript","micro-ui.js":"text/javascript",
             "micro-worker.js":"text/javascript","micro-runtime.js":"text/javascript","micro-weights.js":"text/javascript"};
const requests=[];
const server=http.createServer((req,res)=>{
  requests.push({method:req.method,url:req.url});
  const name=req.url==="/"?"index.html":req.url.slice(1);
  if(req.method!=="GET"||!Object.hasOwn(files,name)){res.writeHead(404);res.end();return;}
  res.writeHead(200,{"Content-Type":files[name]+"; charset=utf-8","Cache-Control":"no-store"});
  res.end(fs.readFileSync(path.join(dir,name)));
});
function bundle(name,prefix){
  return JSON.parse(fs.readFileSync(path.join(dir,name),"utf8").replace(prefix,"").trim().replace(/;$/,""));
}
(async()=>{
  let browser;
  try{
    await new Promise(resolve=>server.listen(0,"127.0.0.1",resolve));
    const origin="http://127.0.0.1:"+server.address().port;
    const data=bundle("data.js","globalThis.AHA_DEMO = ");
    const weights=bundle("micro-weights.js","globalThis.AHA_MICRO_WEIGHTS = ");
    const {create}=require(path.join(dir,"micro-runtime.js"));
    const expected=create(weights).generate("På biblioteket",16);
    const expectedText=(expected.text||"(Tom fortsettelse)")+
      (expected.valid_utf8?"":"\nUgyldige språktegn er erstattet.");
    browser=await ({chromium,webkit}[engine]).launch();
    fs.mkdirSync(shots,{recursive:true});
    const outcomes=[];
    for(const [width,height] of [[390,844],[820,1180],[1180,820]]){
      const context=await browser.newContext({viewport:{width,height},hasTouch:true,
        deviceScaleFactor:1});
      const page=await context.newPage();
      const errors=[],external=[];
      page.on("pageerror",error=>errors.push(String(error)));
      await context.route("**/*",route=>{
        const url=new URL(route.request().url());
        if(url.origin!==origin){external.push(url.href);return route.abort();}
        return route.continue();
      });
      await page.goto(origin,{waitUntil:"load"});
      await page.locator("#send").waitFor({state:"visible"});
      assert.equal(await page.locator("#send").isEnabled(),true);
      assert.match(await page.locator("#mode").innerText(),/Micro tilgjengelig separat/);
      await page.locator("#examples button").first().tap();
      assert.ok(await page.locator(".source").count()>0);
      assert.match(await page.locator(".source").first().innerText(),/Syntetisk demonstrasjonskilde/);
      await page.locator("#question").fill("kvantebananzxyz");
      await page.locator("#send").tap();
      assert.match(await page.locator(".response").last().innerText(),/ingen tilstrekkelig relevant kilde/);
      await page.getByRole("button",{name:"Hvem åpnet?",exact:true}).tap();
      const ambiguous=page.locator(".response").last();
      assert.match(await ambiguous.innerText(),/Flere kilder eller svar passer/);
      assert.equal(await ambiguous.locator(".grounded-answer").count(),0);
      await ambiguous.getByRole("button",{name:"Velg Vaktlogg Pakkhuset",exact:true}).tap();
      const scoped=page.locator(".response").last();
      assert.equal(await scoped.locator(".grounded-answer").innerText(),"Svar: Åsa");
      assert.match(await scoped.locator(".source").innerText(),/Åsa åpnet esken\./);
      await page.getByRole("button",{name:"Hvem lukket?",exact:true}).tap();
      assert.equal(await page.locator(".response").last().locator(".grounded-answer").innerText(),
                   "Svar: Rune");
      await page.locator("#question").fill("Hvem hentet ikke?");
      await page.locator("#send").tap();
      assert.match(await page.locator(".response").last().innerText(),/lar være å gjette/);
      assert.equal(await page.locator(".response").last().locator(".grounded-answer").count(),0);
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
      assert.equal(await page.locator(".study-steps li h3").last().innerText(),"Fotosyntese");
      await page.locator("#study-output summary").first().tap();
      assert.equal(await page.locator("#study-output details[open] .source").count(),2);
      await page.locator("#micro-prompt").fill("På biblioteket");
      await page.locator("#micro-run").tap();
      await page.waitForFunction(()=>!document.getElementById("micro-run").disabled,{},{timeout:35000});
      assert.equal(await page.locator("#micro-output").textContent(),expectedText);
      const dimensions=await page.evaluate(()=>({scroll:document.documentElement.scrollWidth,
        viewport:document.documentElement.clientWidth,local:localStorage.length,session:sessionStorage.length}));
      assert.ok(dimensions.scroll<=dimensions.viewport+1,"Horizontal overflow");
      assert.equal(dimensions.local,0);
      assert.equal(dimensions.session,0);
      assert.deepEqual(errors,[]);
      assert.deepEqual(external,[]);
      await page.screenshot({path:path.join(shots,engine+"-"+width+"x"+height+".png"),fullPage:true});
      await page.locator("#clear").tap();
      assert.equal(await page.locator(".turn").count(),0);
      assert.equal(await page.locator("#topic").inputValue(),"");
      await context.close();
      outcomes.push({width,height,search:true,abstention:true,grounded:true,study:true,worker:true,clear:true,no_external_requests:true});
    }
    assert.ok(requests.every(r=>r.method==="GET"&&(r.url==="/"||Object.hasOwn(files,r.url.slice(1)))));
    assert.ok(requests.some(r=>r.url==="/micro-weights.js"));
    const digest=raw=>crypto.createHash("sha256").update(raw).digest("hex");
    const fingerprint=digest(fs.readdirSync(dir).sort().map(name=>name+":"+digest(fs.readFileSync(path.join(dir,name)))+"\n").join(""));
    const report={engine,site_sha256:fingerprint,synthetic_records:data.rows.length,checks:outcomes,model_tokens:expected.ids.length};
    fs.writeFileSync(path.join(shots,"browser-report.json"),JSON.stringify(report,null,2)+"\n");
    console.log(JSON.stringify(report));
  }finally{
    if(browser)await browser.close();
    await new Promise(resolve=>server.close(resolve));
  }
})().catch(error=>{console.error(error);process.exitCode=1;});

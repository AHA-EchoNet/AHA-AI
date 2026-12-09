/* Real local server, real synthetic model, no mocked API responses. */
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {chromium,webkit}=require("playwright");
const [base,engine,shots]=process.argv.slice(2);
if(!/^http:\/\/127\.0\.0\.1:\d+$/.test(base)||!["chromium","webkit"].includes(engine)||!shots)
  throw Error("Usage: LOOPBACK_URL ENGINE SHOTS");
(async()=>{
  const browser=await ({chromium,webkit}[engine]).launch();
  const checks=[];
  fs.mkdirSync(shots,{recursive:true});
  try{
    for(const [width,height] of [[390,844],[820,1180],[1180,820]]){
      const ctx=await browser.newContext({viewport:{width,height},hasTouch:true});
      const page=await ctx.newPage(), errors=[],external=[],requests=[];
      await ctx.route("**/*",route=>{
        if(new URL(route.request().url()).origin!==base){external.push(route.request().url());return route.abort();}
        return route.continue();
      });
      page.on("pageerror",e=>errors.push(String(e)));
      page.on("request",r=>{
        if(r.method()==="POST"&&new URL(r.url()).origin===base)requests.push({path:new URL(r.url()).pathname,body:r.postDataJSON()});
      });
      const $=selector=>page.locator(selector);
      const waitText=(selector,text)=>page.waitForFunction(([s,t])=>document.querySelector(s)?.textContent.includes(t),[selector,text]);
      const click=selector=>$(selector).tap();
      const ask=async text=>{
        await $("#question").fill(text);
        await click("#send");
        await page.waitForFunction(()=>!document.querySelector("#send").disabled);
      };
      const key=async()=>{
        await $("#memory-subject").fill("koppen");
        await $("#memory-field").fill("farge");
      };
      const save=async(value,action)=>{
        await $("#memory-value").fill(value);
        await $("#memory-excerpt").fill("Fargen er "+value);
        await $("#memory-confirm").check();
        await click('[data-memory="'+action+'"]');
        await waitText("#memory-result",action==="save"?"lagret i økten":"korrigert");
      };
      await page.goto(base);
      await page.waitForFunction(()=>!document.querySelector("#send").disabled);
      assert.match(await page.title(),/5\.0/);
      assert.ok(await $("#insight-panel").isVisible());
      const beforeInsight=requests.length;
      await click("#insight-run");
      await waitText(".insight-audit","Faglig sannhet er ikke verifisert");
      assert.equal(await $(".insight-hypothesis").count(),2);
      assert.equal(await $(".insight-steps li").count(),4);
      assert.deepEqual(requests.slice(beforeInsight),[{path:"/api/insight-demo",body:{action:"preview"}}]);
      assert.ok(await $("#dialectical-panel").isVisible());
      const beforeDialectical=requests.length;
      await click("#dialectical-run");
      await waitText("#dialectical-card","Begrensninger kan flytte");
      assert.deepEqual(requests.slice(beforeDialectical),[{path:"/api/insight-demo",body:{action:"dialectical-preview"}}]);
      await click("#dialectical-discuss");
      await waitText(".dialectical-turn","Hvilke begrensninger");
      assert.equal(await $(".dialectical-turn details").count(),2);
      assert.equal(requests.length,beforeDialectical+1);
      await click("#clear");
      await page.waitForFunction(()=>document.querySelector("#conversation").children.length===0);
      await click("#dialectical-run");
      await waitText("#dialectical-card","Begrensninger kan flytte");
      await click("#dialectical-dismiss");
      await waitText("#dialectical-status","avvist");
      assert.ok(!(await $("#dialectical-card").isVisible()));
      assert.ok(!(await $("#dialectical-run").isVisible()));
      assert.ok(await $("#reading-panel").isVisible());
      await click("#reading-example");
      await click("#reading-run");
      await waitText("#reading-result","Referansekandidat");
      assert.equal(await $("#reading-result .grounded-answer").innerText(),"jenta");
      await $("#reading-source").fill("Først nevnes gutten. Deretter nevnes mannen.");
      await $("#reading-question").fill("Hva viser «han» til i denne fiktive listen?");
      await click("#reading-run");await waitText("#reading-result","Uavklart");
      await $("#reading-mode").selectOption("annotated_action");
      await click("#reading-example");await click("#reading-run");
      await waitText("#reading-result","Svarutdrag i øvelsen");
      assert.equal(await $("#reading-result .grounded-answer").innerText(),"Ada");
      await $("#reading-question").fill("Hvem løftet?");
      await click("#reading-run");await waitText("#reading-result","Ingen støtte i teksten");
      await ask("Hva er fotosyntese?");
      assert.ok(await $(".source").count()>0);
      await ask("kvantebananzxyz");
      await waitText("#conversation","ingen tilstrekkelig relevant kilde");
      assert.ok(await $("#draft-option").isVisible());
      await $("#draft").check();
      await ask("Hva er fotosyntese?");
      assert.ok(await $(".draft").count()>0);
      await $("#draft").uncheck();
      await click("#memory-open");
      await waitText("#memory-result","hukommelsesøkt startet");
      await key();await save("rød","save");
      const prior=requests.length;
      await ask("Hva husker du om «koppen»: «farge»?");
      assert.ok(!requests.slice(prior).some(r=>r.body?.memory_query));
      await page.getByRole("button",{name:"Hent fra samtalehukommelsen",exact:true}).last().tap();
      await waitText(".memory-turn .grounded-answer","rød");
      await save("blå","replace");
      assert.equal(await $(".memory-turn,.memory-suggestion").count(),0);
      await click('[data-memory="ask-current"]');
      await waitText(".memory-turn .grounded-answer","blå");
      await click('[data-memory="ask-original"]');
      await page.waitForFunction(()=>Array.from(document.querySelectorAll(".memory-turn .grounded-answer")).some(e=>e.textContent==="rød"));
      await click('[data-memory="history"]');
      await waitText("#memory-result","erstattet");
      await page.screenshot({path:path.join(shots,engine+"-"+width+"x"+height+".png"),fullPage:true});
      await $("#memory-confirm").check();await click('[data-memory="forget"]');
      await waitText("#memory-result","fjernet fra økten");
      assert.equal(await $(".memory-turn,.memory-suggestion").count(),0);
      await click('[data-memory="ask-current"]');
      await waitText(".memory-turn","Ingen bekreftet opplysning");
      await click("#clear");
      await page.waitForFunction(()=>document.querySelector("#conversation").children.length===0&&!document.querySelector("#memory-open").hidden);
      assert.equal(await $("#memory-value").inputValue(),"");
      assert.equal(await $("#insight-result").innerText(),"");
      assert.ok(await $("#dialectical-run").isVisible());
      assert.equal(await $("#reading-result").innerText(),"");
      assert.equal(await $("#reading-source").inputValue(),"");
      assert.equal(await $("#reading-question").inputValue(),"");
      assert.equal(await page.evaluate(()=>localStorage.length+sessionStorage.length),0);
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth+1));
      assert.deepEqual(errors,[]);
      assert.deepEqual(external,[]);
      assert.ok(requests.filter(r=>r.path==="/api/ask"&&!r.body.memory_query).every(r=>!r.body.session));
      checks.push({width,height,reading_demo:true,insight_demo:true,knowledge:true,abstention:true,experimental_draft:true,explicit_memory_confirmation:true,correction:true,history:true,forget:true,clear:true,no_external_requests:true,no_browser_storage:true});
      await ctx.close();
    }
    const report={engine,checks};
    fs.writeFileSync(path.join(shots,"report.json"),JSON.stringify(report,null,2)+"\n");
    console.log(JSON.stringify(report));
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

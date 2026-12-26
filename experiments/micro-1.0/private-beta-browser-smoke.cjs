/* Real browser + TLS fixture + backend. Never use real credentials. */
const assert=require("node:assert/strict");
const {chromium,webkit}=require("playwright");
const engine=process.argv[2],base="https://aha-beta.test";
if(!["chromium","webkit"].includes(engine))throw Error("Engine required");
(async()=>{
 const browser=await ({chromium,webkit}[engine]).launch();
 const results=[];
 try{
  const anonymous=await browser.newContext();
  try{
   const r=await anonymous.request.get(base+"/api/info");
   assert.equal(r.status(),401);
  }finally{await anonymous.close();}
  for(const loginMode of ["basic","form"]){
  for(const [width,height] of [[390,844],[820,1180],[1180,820]]){
   const ctx=await browser.newContext({viewport:{width,height},hasTouch:true,
      // WebKit's challenge matching can include the explicit default port.
      // Test-only credential; use the native challenge with no origin filter
      // for this isolated fictional fixture, never a real operator credential.
      ...(loginMode==="basic"?{httpCredentials:{username:"aha-beta",password:"b".repeat(64),...(engine==="webkit"?{}:{origin:base})}}:{})});
   try{
    const external=[],errors=[];
    // Observe the real network flow without Playwright interception:
    // WebKit authentication challenges must be handled by the browser.
    ctx.on("request",request=>{
     if(new URL(request.url()).origin!==base)external.push(true);
    });
    const statuses=[];
    ctx.on("response",response=>{
     const u=new URL(response.url());
     if(u.origin===base&&["/","/login","/app.js","/style.css","/api/info","/api/ask","/api/memory","/api/logout"].includes(u.pathname))
       statuses.push([response.request().method(),u.pathname,response.status()]);
    });
    const page=await ctx.newPage();
    page.on("pageerror",e=>errors.push(e.name));
    const $=s=>page.locator(s),click=s=>$(s).tap();
    const wait=(s,t)=>page.waitForFunction(([s,t])=>document.querySelector(s)?.textContent.includes(t),[s,t]);
    const workspace=async name=>{
     await click('[data-workspace="'+name+'"]');
     await page.waitForFunction(n=>!document.querySelector("#workspace-"+n).hidden,name);
    };
    const ask=async text=>{
     await $("#question").fill(text);
     await click("#send");
     await page.waitForFunction(()=>!document.querySelector("#send").disabled);
    };
    try{
     const navigation=await page.goto(base+(loginMode==="form"?"/login":""));
     assert.equal(navigation.status(),200);
     if(loginMode==="form"){
       await page.locator('[name="username"]').fill("aha-beta");
       await page.locator('[name="password"]').fill("b".repeat(64));
       const formResponse=page.waitForResponse(r=>new URL(r.url()).pathname==="/login"&&r.request().method()==="POST");
       await page.getByRole("button",{name:"Logg inn",exact:true}).tap();
       assert.equal((await formResponse).status(),303,"Native form must establish a session");
       await page.waitForURL(base+"/");
       const cookie=(await ctx.cookies()).find(c=>c.name==="__Host-aha-beta");
       assert.ok(cookie?.secure&&cookie.httpOnly&&cookie.sameSite==="Strict");
     }
     await wait("#mode","Privat beta");
    }catch(error){
     console.error("AHA_BETA_STARTUP "+JSON.stringify({engine,width,height,loginMode,statuses,
       mode:await $("#mode").count()?await $("#mode").textContent():null,errors}));
     throw error;
    }
    assert.ok(await page.evaluate(()=>window.isSecureContext));
    assert.equal(await $("#draft-option").isVisible(),false);
    assert.equal(await $('[data-workspace="reading"]').isVisible(),false);
    assert.equal(await $('[data-workspace="insight"]').isVisible(),false);
    await ask("Hva er fotosyntese?");
    assert.ok(await $(".source").count()>0);
    assert.match(await $(".answer-audit summary").last().innerText(),/Svar fra kildeutdrag/);
    assert.equal(await $(".turn").last().locator(".grounded-answer").innerText(),
      "Svar: Planter bruker lysenergi til å danne sukker fra vann og karbondioksid.");
    assert.equal(await $(".turn").last().locator(".draft").count(),0);
    await ask("kvantebananzxyz");
    await wait("#conversation","ingen tilstrekkelig relevant kilde");
    await workspace("memory");
    await click("#memory-open");
    await wait("#memory-result","hukommelsesøkt startet");
    await $("#memory-subject").fill("koppen");
    await $("#memory-field").fill("farge");
    for(const [value,action,message] of [["rød","save","lagret i økten"],["blå","replace","korrigert"]]){
     await $("#memory-value").fill(value);
     await $("#memory-excerpt").fill("Fargen er "+value);
     await $("#memory-confirm").check();
     await click('[data-memory="'+action+'"]');
     await wait("#memory-result",message);
    }
    await click('[data-memory="ask-current"]');
    await wait(".memory-turn .grounded-answer","blå");
    await page.getByRole("button",{name:"Hva var det opprinnelig?",exact:true}).tap();
    await page.waitForFunction(()=>document.querySelector(".memory-turn:last-child .grounded-answer")?.textContent==="rød");
    await workspace("memory");
    await $("#memory-confirm").check();
    await click('[data-memory="forget"]');
    await wait("#memory-result","fjernet fra økten");
    await click('[data-memory="ask-current"]');
    await wait(".memory-turn","Ingen bekreftet opplysning");
    await click("#clear");
    await page.waitForFunction(()=>document.querySelector("#conversation").children.length===0&&!document.querySelector("#memory-open").hidden);
    assert.equal(await page.evaluate(()=>localStorage.length+sessionStorage.length),0);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth+1));
    assert.deepEqual(external,[]);
    assert.deepEqual(errors,[]);
    if(loginMode==="form"){
      const old=(await ctx.cookies()).find(c=>c.name==="__Host-aha-beta");
      await click("#logout");
      await page.waitForURL(base+"/login");
      assert.ok(!(await ctx.cookies()).some(c=>c.name==="__Host-aha-beta"));
      const check=await browser.newContext();
      try{
        const r=await check.request.get(base+"/api/info",{headers:{Cookie:old.name+"="+old.value}});
        assert.equal(r.status(),401);
      }finally{await check.close();}
    }
    results.push({width,height,loginMode,logout_revocation:loginMode==="form",secure_context:true,authenticated:true,source_audit:true,abstention:true,
       memory_correction:true,followup:true,forget:true,clear:true,restricted_features:true,no_external_requests:true,no_browser_storage:true});
   }finally{await ctx.close();}
  }
  }
  console.log("AHA_PRIVATE_BETA_BROWSER "+JSON.stringify({engine,anonymous_denied:true,certificate_errors_ignored:false,results}));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

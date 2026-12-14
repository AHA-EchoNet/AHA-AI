const {test}=require("node:test"),assert=require("node:assert/strict"),{mkdtempSync,rmSync}=require("node:fs"),{tmpdir}=require("node:os"),{join}=require("node:path"),playwright=require("playwright");
test("FilmMaker AI director pilot in "+(process.env.AHA_BROWSER||"chromium"),async()=>{
 const {startFilmPilot}=await import("./film-pilot-host.mjs"),directory=mkdtempSync(join(tmpdir(),"aha-film-browser-"));
 let server,browser;
 try{
  server=await startFilmPilot({directory});browser=await playwright[process.env.AHA_BROWSER||"chromium"].launch();
  const page=await browser.newPage({viewport:{width:1194,height:834},hasTouch:true});const errors=[];page.on("pageerror",e=>errors.push(e.message));page.on("dialog",d=>d.accept());
  const wait=async text=>page.waitForFunction(t=>document.getElementById("status").textContent.includes(t),text);
  await page.goto(server.origin);await wait("Prosjektet er klart");
  await page.getByRole("button",{name:"Registrer utgangspunkt",exact:true}).click();await wait("Revisjonskontroll lagret");
  await page.locator('[data-shot="1"]').click();
  await page.locator("#instruction").fill("Bruk 70 mm objektiv");
  await page.locator("#request").click();await wait("Forslag klart");
  assert.match(await page.locator("#result").innerText(),/50 → 70/);
  assert.match(await page.locator("#shot-values").innerText(),/50 mm/);
  await page.reload();await wait("Forslag klart");assert.match(await page.locator("#result").innerText(),/50 → 70/);
  await page.locator("#apply").click();await wait("godkjent og lagret");
  await page.locator('[data-shot="1"]').click();assert.match(await page.locator("#shot-values").innerText(),/70 mm/);
  await page.getByRole("button",{name:"Lagre kontrollpunkt",exact:true}).click();await wait("Revisjonskontroll lagret");
  await page.locator("#undo").click();await wait("Endringer angret");assert.match(await page.locator("#shot-values").innerText(),/50 mm/);
  await page.getByRole("button",{name:"Samordnet regi",exact:true}).click();await wait("Forslag klart");assert.match(await page.locator("#result").innerText(),/Spillestil/);
  await page.locator("#discard").click();await wait("Forslag avvist");
  await page.getByRole("button",{name:"Dramaturgi",exact:true}).click();await wait("Analyse ferdig");assert.match(await page.locator("#result").innerText(),/Jeg vil ikke fortelle det/);
  await page.getByRole("button",{name:"Revisjonsplan",exact:true}).click();await wait("Analyse ferdig");
  await page.setViewportSize({width:390,height:844});
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  assert.deepEqual(errors,[]);
  await page.close();await server.close();server=await startFilmPilot({directory});
  const restored=await browser.newPage({viewport:{width:1194,height:834}});restored.on("dialog",d=>d.accept());
  await restored.goto(server.origin);await restored.waitForFunction(()=>document.getElementById("status").textContent.includes("Prosjektet er klart"));
  assert.match(await restored.locator("#history-count").innerText(),/2 kontrollpunkter/);
  await restored.getByRole("button",{name:"Vis historikk",exact:true}).click();await restored.waitForFunction(()=>document.getElementById("status").textContent.includes("Revisjonshistorikk hentet"));
  assert.match(await restored.locator("#result").innerText(),/Revisjon 0/);assert.match(await restored.locator("#result").innerText(),/Revisjon 1/);
  await restored.close();
 }finally{if(browser)await browser.close();if(server)await server.close();rmSync(directory,{recursive:true,force:true});}
});
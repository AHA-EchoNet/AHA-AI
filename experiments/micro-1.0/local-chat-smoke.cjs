/* Real local server, real synthetic model, no mocked API responses. */
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {chromium,webkit}=require("playwright");
const [base,engine,shots,contrastBase,localBase]=process.argv.slice(2);
if(!/^http:\/\/127\.0\.0\.1:\d+$/.test(base)||!["chromium","webkit"].includes(engine)||!shots)
  throw Error("Usage: LOOPBACK_URL ENGINE SHOTS [COMPARISON_FIXTURE_LOOPBACK_URL]");
if(contrastBase&&!/^http:\/\/127\.0\.0\.1:\d+$/.test(contrastBase))throw Error("Invalid comparison fixture address");
if(localBase&&!/^http:\/\/127\.0\.0\.1:\d+$/.test(localBase))throw Error("Invalid local retrieval fixture address");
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
      const workspace=async name=>{
        await click('[data-workspace="'+name+'"]');
        await page.waitForFunction(n=>!document.querySelector("#workspace-"+n).hidden,name);
        assert.equal(await page.locator('[data-workspace][aria-pressed="true"]').count(),1);
        assert.equal(await page.locator(".workspace:visible").count(),1);
      };
      const ask=async text=>{
        await $("#question").fill(text);
        await click("#send");
        await page.waitForFunction(()=>!document.querySelector("#send").disabled);
      };
      const sampleDraft=async text=>{
        const response=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/ask" &&
          r.request().method()==="POST" && r.request().postDataJSON().question===text);
        await ask(text);
        const draft=(await (await response).json()).experimental_generation;
        assert.equal(draft.status,"unverified");
        assert.equal(typeof draft.text,"string");
        const block=$(".turn").last().locator(".draft");
        const outcome=!draft.valid_utf8?"invalid":draft.text.trim()?"unverified":"empty";
        assert.equal(await block.getAttribute("data-outcome"),outcome);
        const visible=await block.locator("p").first().textContent();
        assert.ok(visible.trim());
        if(outcome==="empty") assert.match(visible,/Micro ga ingen tekst/);
        if(outcome==="unverified") assert.equal(visible,draft.text);
        return draft.text;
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
      assert.equal(await page.title(),"AHA AI · Academy 11.4");
      assert.ok(await $("#workspace-chat").isVisible());
      assert.ok(await $("#chat-welcome").isVisible());
      assert.ok(!(await $("#memory-panel").isVisible()));
      const beforeNav=requests.length;
      await workspace("insight");
      assert.equal(requests.length,beforeNav);
      assert.ok(await $("#insight-panel").isVisible());
      const beforeInsight=requests.length;
      await click("#insight-run");
      await waitText(".insight-audit","Faglig sannhet er ikke verifisert");
      assert.equal(await $(".insight-hypothesis").count(),2);
      assert.equal(await $(".insight-steps li").count(),4);
      assert.deepEqual(requests.slice(beforeInsight),[{path:"/api/insight-demo",body:{action:"preview"}}]);
      assert.ok(await $("#dialectical-panel").isVisible());
      await click("#dialectical-repeat");
      await waitText("#dialectical-status","Ingen ny innsikt");
      assert.ok(!(await $("#dialectical-card").isVisible()));
      assert.ok(await $("#dialectical-reading").isVisible());
      const beforeDialectical=requests.length;
      await click("#dialectical-run");
      await waitText("#dialectical-card","Begrensninger kan flytte");
      assert.deepEqual(requests.slice(beforeDialectical),[{path:"/api/insight-demo",body:{action:"knowledge-encounter",source_id:"film-reading"}}]);
      await click("#dialectical-discuss");
      await waitText(".dialectical-turn","Hvilke begrensninger");
      assert.equal(await $(".dialectical-turn .response > details:not(#reflection-editor)").count(),2);
      assert.equal(await $("#reflection-editor").count(),1);
      assert.equal(requests.length,beforeDialectical+1);
      await click("#reflection-editor summary");
      await $("#reflection-outcome").selectOption("revise");
      await $("#reflection-claim").fill("Ulike begrensninger kan flytte utforskningen mellom virkemidler.");
      await $("#reflection-preserved").fill("Frihet kan åpne for variasjon.");
      await $("#reflection-changed").fill("Skiller mellom ulike handlingsrom.");
      await $("#reflection-alternative").fill("Forskjellen kan skyldes gruppenes erfaring.");
      await $("#reflection-open_question").fill("Hvordan kan erfaring kontrolleres?");
      await click("#reflection-form button");
      await waitText("#reflection-result","Ditt refleksjonsutkast");
      assert.match(await $("#reflection-result").innerText(),/Hvordan kan erfaring kontrolleres/);
      assert.equal(requests.at(-1).body.action,"dialectical-reflect");
      assert.equal(requests.length,beforeDialectical+2);
      await click("#clear");
      await page.waitForFunction(()=>document.querySelector("#conversation").children.length===0);
      await workspace("insight");
      await click("#dialectical-run");
      await waitText("#dialectical-card","Begrensninger kan flytte");
      await click("#dialectical-dismiss");
      await waitText("#dialectical-status","avvist");
      assert.ok(!(await $("#dialectical-card").isVisible()));
      assert.ok(!(await $("#dialectical-run").isVisible()));
      await workspace("reading");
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
      await workspace("chat");
      await ask("Hva er fotosyntese?");
      assert.ok(await $(".source").count()>0);
      assert.ok(!(await $("#chat-welcome").isVisible()));
      const audit=$(".answer-audit").last();
      assert.match(await audit.locator("summary").innerText(),/Svar fra kildeutdrag/);
      assert.equal(await $(".turn").last().locator(".grounded-answer").innerText(),
        "Svar: Planter bruker lysenergi til å danne sukker fra vann og karbondioksid.");
      await audit.locator("summary").tap();
      assert.match(await audit.innerText(),/Faktisk sannhet er ikke uavhengig verifisert/);
      await ask("Vis kilden");
      assert.match(await $(".answer-audit summary").last().innerText(),/Kildegrunnlag fra tidligere svar/);
      assert.equal(await $(".turn").last().locator(".grounded-answer").count(),0);
      assert.match(await $(".turn").last().innerText(),/Planter bruker lysenergi/);
      await ask("Forklar mer");
      assert.equal(await $(".turn").last().locator(".grounded-answer").innerText(),
        "Svar: Planter bruker lysenergi til å danne sukker fra vann og karbondioksid.");
      await ask("Hvorfor?");
      assert.equal(await $(".turn").last().locator(".grounded-answer").count(),0);
      assert.match(await $(".turn").last().innerText(),/ikke en entydig uttrykkelig forklaring/);
      await ask("Hva bruker planter til å danne sukker fra vann og karbondioksid?");
      assert.equal(await $(".turn").last().locator(".grounded-answer").innerText(),"Svar: Lysenergi.");
      await ask("Hva brukes det til?");
      assert.equal(await $(".turn").last().locator(".grounded-answer").innerText(),
        "Svar: Til å danne sukker fra vann og karbondioksid.");
      await ask("Hva er forskjellen mellom fotosyntese og tidevann?");
      // Tidevann is in a held-out evaluation group, not retrieval. Never
      // promote it merely so a positive browser test can pass.
      const conceptPair=$(".turn").last();
      assert.equal(await conceptPair.locator(".grounded-answer").count(),0);
      assert.equal(await conceptPair.locator(".source").count(),0);
      assert.match(await conceptPair.innerText(),/mangler en entydig fagkilde/);
      await ask("Sammenlign fotosyntese og ukjent");
      assert.equal(await $(".turn").last().locator(".source").count(),0);
      assert.match(await $(".turn").last().innerText(),/mangler en entydig fagkilde/);
      await ask("kvantebananzxyz");
      await waitText("#conversation","ingen tilstrekkelig relevant kilde");
      assert.match(await $(".answer-audit summary").last().innerText(),/Uavklart/);
      assert.ok(await $("#draft-option").isVisible());
      await $("#draft").check();
      // A supported exact question remains source-grounded even with the
      // draft option on. Exercise the real model on an explicitly unstructured
      // source lookup instead, preserving the original generation test.
      await ask("Hva er fotosyntese?");
      assert.equal(await $(".turn").last().locator(".draft").count(),0);
      assert.equal(await $(".turn").last().locator(".grounded-answer").innerText(),
        "Svar: Planter bruker lysenergi til å danne sukker fra vann og karbondioksid.");
      const sourceDraft=await sampleDraft("Fotosyntese");
      assert.match(await $(".turn").last().innerText(), /lysenergi/);
      await $("#draft").uncheck();
      await ask("Hva bygger du det på?");
      assert.match(await $(".turn").last().innerText(), /lysenergi/);
      await ask("Kilde A (morgen, måling): Prøven er varm.");
      await $("#draft").check();
      const conflictDraft=await sampleDraft("Kilde B (kveld, anslag): Prøven er ikke varm.");
      const observationComparison=await $(".turn").last().innerText();
      assert.match(observationComparison,/Kildene rapporterer ulike utfall/);
      assert.match(observationComparison,/ulike registrerte tidsrom eller metoder/);
      assert.match(observationComparison,/ikke nødvendigvis en motsetning/);
      assert.doesNotMatch(observationComparison,/Kildene er uenige/);
      assert.equal(await $(".turn").last().locator(".draft").count(),1);
      assert.doesNotMatch(await $(".turn").last().locator(".draft").innerText(), /får ikke plass/);

      // Only these two synthetic samples are printed. No chat history is logged.
      if(width===390) console.log(JSON.stringify({syntheticMicroSamples:{
        source:sourceDraft.slice(0,160),conflict:conflictDraft.slice(0,160)}}));
      await $("#draft").uncheck();
      await ask("Hva bør vi teste?");
      assert.match(await $(".turn").last().innerText(), /Endre bare/);
      await ask("Kilde B (morgen, måling): Prøven er varm.");
      await ask("Hva endret seg?");
      assert.match(await $(".turn").last().innerText(), /Observasjon 2 og 3/);
      await ask("Ny påstand");
      await ask("Hva vet vi?");
      assert.match(await $(".turn").last().innerText(), /Hvilket emne/);
      await ask("Start personøvelse");
      await ask("Oda mener at prøven er varm.");
      await ask("Kilde A: Prøven er varm.");
      await ask("Kilde B: Prøven er ikke varm.");
      await $("#draft").check();
      const verdict=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/ask" &&
        r.request().method()==="POST" && r.request().postDataJSON().question==="Hva mener Oda?");
      await ask("Hva mener Oda?");
      const compared=await (await verdict).json();
      assert.equal(compared.comparison.status,"konflikt");
      assert.ok(["matched","rejected","invalid"].includes(compared.comparison.model));
      assert.equal(compared.truth_verified,false);
      assert.match(await $(".turn").last().innerText(),/Observasjonene spriker/);
      assert.equal(await $(".turn").last().locator(".draft").count(),0);
      assert.match(await $(".turn").last().locator("summary").last().innerText(),/Grunnlag/);
      console.log("Academy13 model check",compared.comparison.model);
      await $("#draft").uncheck();
      await ask("Avslutt øvelse");
      await ask("Vurder tekst: Er hallen åpen? Nora tror at den er åpen, men Liv sier at den er stengt.");
      const reading=$(".turn").last();
      assert.match(await reading.innerText(),/taler mot/);
      await reading.locator("summary").last().tap();
      assert.match(await reading.innerText(),/Nora · usikker opplysning/);
      assert.match(await reading.innerText(),/Liv · tyder på stengt/);
      assert.equal(await reading.locator("blockquote").count(),2);
      await workspace("memory");
      await click("#memory-open");
      await waitText("#memory-result","hukommelsesøkt startet");
      await key();await save("rød","save");
      await workspace("chat");
      const prior=requests.length;
      await ask("Hva husker du om «koppen»: «farge»?");
      assert.ok(!requests.slice(prior).some(r=>r.body?.memory_query));
      await page.getByRole("button",{name:"Hent fra samtalehukommelsen",exact:true}).last().tap();
      await waitText(".memory-turn .grounded-answer","rød");
      await workspace("memory");
      await save("blå","replace");
      assert.equal(await $(".memory-turn,.memory-suggestion").count(),0);
      await click('[data-memory="ask-current"]');
      await waitText(".memory-turn .grounded-answer","blå");
      await page.getByRole("button",{name:"Hva var det opprinnelig?",exact:true}).tap();
      await page.waitForFunction(()=>document.querySelector(".memory-turn:last-child .grounded-answer")?.textContent==="rød");
      await page.getByRole("button",{name:"Hva er det nå?",exact:true}).tap();
      await page.waitForFunction(()=>document.querySelector(".memory-turn:last-child .grounded-answer")?.textContent==="blå");
      assert.equal(await $(".memory-followup-actions").count(),1);
      assert.equal(requests.filter(r=>r.body?.memory_followup).length,2);
      await workspace("memory");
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
      assert.ok(await $("#workspace-chat").isVisible());
      assert.ok(await $("#chat-welcome").isVisible());
      await workspace("insight");
      assert.ok(await $("#dialectical-run").isVisible());
      await workspace("reading");
      assert.equal(await $("#reading-result").innerText(),"");
      assert.equal(await $("#reading-source").inputValue(),"");
      assert.equal(await $("#reading-question").inputValue(),"");
      assert.equal(await page.evaluate(()=>localStorage.length+sessionStorage.length),0);
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth+1));
      assert.deepEqual(errors,[]);
      assert.deepEqual(external,[]);
      assert.ok(requests.filter(r=>r.path==="/api/ask"&&!r.body.memory_query).every(r=>!r.body.session));
      checks.push({width,height,reading_demo:true,insight_demo:true,knowledge:true,abstention:true,experimental_draft:true,explicit_memory_confirmation:true,correction:true,contextual_followup:true,workspace_navigation:true,answer_audit:true,history:true,forget:true,clear:true,no_external_requests:true,no_browser_storage:true});
      await ctx.close();
    }
    // Separate disposable synthetic fixture: the original pinned model and
    // evaluation split above stay untouched. Same real /api/ask and web UI.
    const comparisonChecks=[];
    if(contrastBase){
      for(const [width,height] of [[390,844],[820,1180],[1180,820]]){
        const ctx=await browser.newContext({viewport:{width,height},hasTouch:true});
        const page=await ctx.newPage(),errors=[],external=[];
        await ctx.route("**/*",route=>{
          if(new URL(route.request().url()).origin!==contrastBase){external.push(route.request().url());return route.abort();}
          return route.continue();
        });
        page.on("pageerror",e=>errors.push(String(e)));
        await page.goto(contrastBase);
        await page.waitForFunction(()=>!document.querySelector("#send").disabled);
        const ask=async text=>{
          await page.locator("#question").fill(text);
          await page.locator("#send").tap();
          await page.waitForFunction(()=>!document.querySelector("#send").disabled);
          return page.locator(".turn").last();
        };
        const pair=await ask("Hva er forskjellen mellom ny beregning og ny undersøkelse?");
        assert.equal(await pair.locator(".grounded-answer").innerText(),"To faglige beskrivelser");
        assert.deepEqual(await pair.locator("article.source h3").allTextContents(),["Ny beregning","Ny undersøkelse"]);
        const contrast=pair.locator(".reviewed-contrast");
        assert.match(await contrast.innerText(),/Ada dataene, mens Bo samler nye data/);
        await contrast.locator("summary").tap();
        assert.deepEqual(await contrast.locator("blockquote").allTextContents(),["samme dataene","nye data"]);
        const rationaleLink=contrast.getByRole("link",{name:"Begrunnelsens kilde · example.invalid"});
        assert.equal(await rationaleLink.getAttribute("href"),"https://example.invalid/synthetic-distinction");
        assert.ok(await rationaleLink.isVisible());
        assert.match(await contrast.innerText(),/ikke en uavhengig bekreftet sannhet/);
        const replay=await ask("Vis kildene");
        assert.deepEqual(await replay.locator("article.source h3").allTextContents(),["Ny beregning","Ny undersøkelse"]);
        assert.match(await replay.locator(".reviewed-contrast").innerText(),/Ada dataene, mens Bo samler nye data/);
        await page.screenshot({path:path.join(shots,"comparison-"+engine+"-"+width+".png"),fullPage:true});
        const noContrast=await ask("Sammenlign fotosyntese og klorofyll");
        assert.equal(await noContrast.locator(".reviewed-contrast").count(),0);
        assert.equal(await noContrast.locator("article.source").count(),2);
        const sourced=await ask("Hva er kildetest?");
        const registered=sourced.locator(".registered-fagverk-sources");
        assert.equal(await registered.count(),1);
        await registered.locator("summary").tap();
        assert.match(await registered.innerText(),/ikke uavhengig kontrollert/);
        assert.equal(await registered.getByRole("link",{name:"Fiktiv fagkilde · Testinstitutt"}).getAttribute("href"),
                     "https://example.invalid/registered");
        assert.match(await registered.innerText(),/Testavsnitt 1/);
        assert.deepEqual(errors,[]);assert.deepEqual(external,[]);
        assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth+1));
        comparisonChecks.push({width,height,reviewed_contrast:true,source_spans:true,rationale_source:true,registered_claim_chain:true,replay:true,related_not_contrast:true});
        await ctx.close();
      }
    }
    const localRetrievalChecks=[];
    if(localBase){
      for(const [width,height] of [[390,844],[820,1180],[1180,820]]){
        const ctx=await browser.newContext({viewport:{width,height},hasTouch:true});
        const page=await ctx.newPage(),errors=[],external=[];
        await ctx.route("**/*",route=>{
          if(new URL(route.request().url()).origin!==localBase){external.push(route.request().url());return route.abort();}
          return route.continue();
        });
        page.on("pageerror",e=>errors.push(String(e)));
        await page.goto(localBase);
        await page.waitForFunction(()=>!document.querySelector("#send").disabled);
        assert.match(await page.locator("#mode").textContent(),/Lokalt kildeoppslag/);
        assert.ok(!(await page.locator("#draft-option").isVisible()));
        assert.match(await page.locator("#question-note").innerText(),/lokale fagtekstene/);
        assert.equal(await page.locator("#question").getAttribute("placeholder"),"Hva vil du forstå?");
        assert.doesNotMatch(await page.locator("#question-note").innerText(),/husker du om/);
        const ask=async text=>{
          await page.locator("#question").fill(text);
          await page.locator("#send").tap();
          await page.waitForFunction(()=>!document.querySelector("#send").disabled);
          return page.locator(".turn").last();
        };
        const definition=await ask("Hva er Prøvebegrep?");
        assert.equal(await definition.locator(".grounded-answer").innerText(),"Svar: En fiktiv definisjon for lokal kildeprøve.");
        assert.equal(await definition.locator(".local-answer").count(),1);
        assert.equal(await definition.locator("details.source-details").count(),1);
        assert.equal(await definition.locator("details.source-details").getAttribute("open"),null);
        await definition.locator("details.source-details summary").tap();
        assert.ok(await definition.locator("article.source").isVisible());
        await definition.locator("details.answer-audit summary").tap();
        assert.match(await definition.innerText(),/ikke modelltrening/);
        const replay=await ask("Vis kilden");
        assert.equal(await replay.locator("article.source h3").innerText(),"Prøvebegrep");
        const why=await ask("Hvorfor?");
        assert.equal(await why.locator(".grounded-answer").count(),0);
        const related=await ask("Vis andre notater fra samme kilde");
        assert.equal(await related.locator(".grounded-answer").count(),0);
        assert.match(await related.innerText(),/Andre notater fra samme kilde/);
        assert.match(await related.innerText(),/Samme kilde og versjon/);
        assert.equal(await related.locator("article.source").count(),2);
        assert.match(await related.innerText(),/Kontrollbegrep/);
        const pair=await ask("Sammenlign Prøvebegrep og Kontrollbegrep");
        assert.equal(await pair.locator("article.source").count(),2);
        const pairReplay=await ask("Vis kildene");
        assert.equal(await pairReplay.locator("article.source").count(),2);
        const candidate=await ask("Hva sa forfatterne om Oaklands parker?");
        assert.equal(await candidate.locator(".grounded-answer").count(),0);
        assert.match(await candidate.innerText(),/mulige gjennomgåtte emner/);
        assert.equal(await candidate.locator("article.source h3").innerText(),"Fiktiv Oakland-studie");
        const before=await page.locator(".turn").count();
        await candidate.getByRole("button",{name:"Spør om emnet"}).tap();
        assert.equal(await page.locator("#question").inputValue(),"Forklar Fiktiv Oakland-studie");
        assert.equal(await page.locator(".turn").count(),before);
        await page.locator("#send").tap();
        await page.waitForFunction(()=>!document.querySelector("#send").disabled);
        assert.equal(await page.locator(".turn").last().locator(".grounded-answer").innerText(),
          "Svar: Studien beskriver parker i Oakland. Den gjelder en avgrenset observasjon. Det beviser ikke at alle parker er like.");
        const limitAnswer=await ask("Hva er begrensningen?");
        assert.equal(await limitAnswer.locator(".grounded-answer").innerText(),"Svar: Det beviser ikke at alle parker er like.");
        assert.match(await limitAnswer.innerText(),/uttrykkelig faglig avgrensning/);
        assert.equal(await limitAnswer.locator("details.source-details").getAttribute("open"),null);
        const limitReplay=await ask("Vis kilden");
        assert.match(await limitReplay.locator("article.source").innerText(),/Studien beskriver parker i Oakland/);
        assert.match(await limitReplay.locator("article.source").innerText(),/Det beviser ikke at alle parker er like/);
        const pending=await ask("Vis foreslåtte faglige forbindelser");
        assert.equal(await pending.locator(".grounded-answer").count(),0);
        assert.match(await pending.innerText(),/Faglige forbindelser til vurdering/);
        assert.match(await pending.innerText(),/ikke faglig godkjent/);
        assert.match(await pending.innerText(),/Fiktiv Sandvik-studie/);
        assert.equal(await pending.locator("article.source").count(),2);
        const pendingTurnCount=await page.locator(".turn").count();
        await pending.getByRole("button",{name:"Sammenlign fagtekstene"}).tap();
        assert.equal(await page.locator("#question").inputValue(),"Sammenlign «Fiktiv Oakland-studie» og «Fiktiv Sandvik-studie»");
        assert.equal(await page.locator(".turn").count(),pendingTurnCount);
        await page.locator("#send").tap();
        await page.waitForFunction(()=>!document.querySelector("#send").disabled);
        assert.equal(await page.locator(".turn").last().locator("article.source").count(),2);
        assert.match(await page.locator(".turn").last().innerText(),/To faglige beskrivelser/);
        const proposal=page.locator(".turn").last().locator(".pending-comparison");
        assert.equal(await proposal.count(),1);
        assert.match(await proposal.innerText(),/Forslag til faglig sammenheng · ikke godkjent/);
        assert.equal(await proposal.locator("details a").count(),2);
        await proposal.getByRole("button",{name:"Undersøk alternative forklaringer"}).tap();
        assert.equal(await page.locator("#question").inputValue(),"Hvilke alternative forklaringer kan vi undersøke?");
        await page.locator("#send").tap();
        await page.waitForFunction(()=>!document.querySelector("#send").disabled);
        const investigation=page.locator(".turn").last();
        assert.equal(await investigation.locator(".pending-investigation").count(),1);
        assert.match(await investigation.locator(".pending-investigation").innerText(),/åpningstidene/);
        assert.match(await investigation.locator(".pending-investigation").innerText(),/transportmuligheter/);
        assert.match(await investigation.locator(".pending-investigation").innerText(),/Slik kan forklaringene skilles/);
        assert.match(await investigation.locator(".pending-investigation").innerText(),/ikke faglig godkjent/);
        assert.equal(await investigation.locator("details.source-details").getAttribute("open"),null);
        assert.equal(await investigation.locator("article.source").count(),2);
        const evidenceAssessment=await ask("Hva er forskjellen i kildenes faktiske resultater?");
        assert.equal(await evidenceAssessment.locator(".pending-evidence-assessment").count(),1);
        assert.match(await evidenceAssessment.locator(".pending-evidence-assessment").innerText(),/Ulike definisjoner/);
        assert.match(await evidenceAssessment.locator(".pending-evidence-assessment").innerText(),/Fiktiv Oakland-studie/);
        assert.match(await evidenceAssessment.locator(".pending-evidence-assessment").innerText(),/Fiktiv Sandvik-studie/);
        assert.match(await evidenceAssessment.locator(".pending-evidence-assessment").innerText(),/Hva det endrer/);
        assert.match(await evidenceAssessment.locator(".pending-evidence-assessment").innerText(),/ikke en godkjent konklusjon/);
        assert.equal(await evidenceAssessment.locator("details.source-details").getAttribute("open"),null);
        assert.equal(await evidenceAssessment.locator("article.source").count(),2);
        const proposedReplay=await ask("Hva skiller dem?");
        assert.equal(await proposedReplay.locator(".pending-comparison").count(),1);
        assert.equal(await proposedReplay.locator("article.source").count(),2);
        assert.equal(await proposedReplay.locator(".grounded-answer").count(),0);
        assert.match(await proposedReplay.innerText(),/ikke utledet eller godkjent/);
        assert.equal(await proposedReplay.locator("details.source-details").getAttribute("open"),null);
        await proposedReplay.locator("details.source-details summary").tap();
        assert.ok(await proposedReplay.locator("article.source").first().isVisible());
        const explicitSources=await ask("Vis kildene");
        assert.equal(await explicitSources.locator("details.source-details").count(),0);
        assert.ok(await explicitSources.locator("article.source").first().isVisible());

        const pairLimits=await ask("Vis begrensningene i begge kildene");
        assert.equal(await pairLimits.locator(".pair-limits").count(),1);
        assert.deepEqual(await pairLimits.locator(".pair-limits strong").allTextContents(),["Fiktiv Oakland-studie","Fiktiv Sandvik-studie"]);
        assert.match(await pairLimits.locator(".pair-limits").innerText(),/Det beviser ikke at alle parker er like/);
        assert.match(await pairLimits.locator(".pair-limits").innerText(),/Den gjelder en annen avgrenset observasjon/);
        assert.match(await pairLimits.locator(".pair-limits").innerText(),/ikke i seg selv grunnlag/);
        assert.equal(await pairLimits.locator("details.source-details").getAttribute("open"),null);
        await pairLimits.locator("details.source-details summary").tap();
        assert.equal(await pairLimits.locator("article.source").count(),2);
        const missingLimits=await ask("Sammenlign Prøvebegrep og Kontrollbegrep");
        assert.equal(await missingLimits.locator("article.source").count(),2);
        const unavailable=await ask("Vis begrensningene i begge kildene");
        assert.equal(await unavailable.locator(".pair-limits").count(),0);
        assert.match(await unavailable.innerText(),/ikke to eksplisitt gjennomgåtte/);

        const binding=await ask("Hvor er Mina ifølge kilden?");
        assert.equal(await binding.locator(".grounded-answer").innerText(),"Svar: I lesesalen.");
        assert.match(await binding.innerText(),/ikke en bekreftet nåværende posisjon/);
        assert.equal(await binding.locator("details.source-details").getAttribute("open"),null);
        const bindingSource=await ask("Vis kilden");
        assert.match(await bindingSource.locator("article.source").innerText(),/Mina er i lesesalen/);
        assert.doesNotMatch(await bindingSource.locator("article.source").innerText(),/Nora er i verkstedet/);
        const liveLocation=await ask("Hvor er Mina akkurat nå?");
        assert.equal(await liveLocation.locator(".grounded-answer").count(),0);

        const negative=await ask("Har Ole en nøkkel ifølge kilden?");
        assert.equal(await negative.locator(".grounded-answer").innerText(),"Svar: Nei.");
        assert.match(await negative.innerText(),/Kilden motsier/);
        const unknown=await ask("Har Rune et kart ifølge kilden?");
        assert.equal(await unknown.locator(".grounded-answer").innerText(),"Svar: Uavklart.");
        assert.match(await unknown.innerText(),/uttrykkelig at dette er uavklart/);
        const opposed=await ask("Har Linn en nøkkel ifølge kilden?");
        assert.equal(await opposed.locator(".grounded-answer").innerText(),"Ulike kildeutsagn");
        assert.match(await opposed.innerText(),/kan ikke avgjøre hvilken som er riktig/);
        assert.equal(await opposed.locator("article.source").count(),2);
        assert.deepEqual(await opposed.locator(".source-polarity").allTextContents(),["Kilden bekrefter","Kilden motsier"]);
        const oppositeReplay=await ask("Vis kildene");
        assert.equal(await oppositeReplay.locator("article.source").count(),2);
        assert.deepEqual(await oppositeReplay.locator(".source-polarity").allTextContents(),["Kilden bekrefter","Kilden motsier"]);
        const reviewedYes=await ask("Gjelder Oakland-studien en avgrenset observasjon?");
        assert.equal(await reviewedYes.locator(".grounded-answer").innerText(),"Svar: Ja. Den gjelder en avgrenset observasjon.");
        const reviewedNo=await ask("Beviser Oakland-studien at alle parker er like?");
        assert.equal(await reviewedNo.locator(".grounded-answer").innerText(),"Svar: Nei. Det beviser ikke at alle parker er like.");
        const reviewedUnknown=await ask("Vil parkene i en annen by være like?");
        assert.equal(await reviewedUnknown.locator(".grounded-answer").innerText(),"Svar: Uavklart. Det beviser ikke at alle parker er like.");
        assert.match(await reviewedUnknown.innerText(),/Uavklart betyr ikke at den er feil/);
        const editorialReplay=await ask("Vis kilden");
        assert.match(await editorialReplay.locator("article.source").innerText(),/Studien beskriver parker i Oakland/);
        const noScope=await ask("Har Ole en nøkkel?");
        assert.equal(await noScope.locator(".grounded-answer").count(),0);

        assert.deepEqual(errors,[]);assert.deepEqual(external,[]);
        assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth+1));
        await page.screenshot({path:path.join(shots,"local-retrieval-"+engine+"-"+width+".png"),fullPage:true});
        localRetrievalChecks.push({width,height,source_only:true,definition:true,replay:true,comparison:true,same_source:true,candidate_navigation:true,pending_connections:true,pending_comparison:true,explicit_location_binding:true,reviewed_limit_followup:true,source_polarity_conflict:true,reviewed_editorial_polarity:true,reviewed_pair_limits:true,pending_investigation:true,pending_evidence_assessment:true,no_model:true});
        await ctx.close();
      }
    }
    const report={engine,checks,comparisonChecks,localRetrievalChecks};
    fs.writeFileSync(path.join(shots,"report.json"),JSON.stringify(report,null,2)+"\n");
    console.log(JSON.stringify(report));
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

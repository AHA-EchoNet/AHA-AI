"use strict";
const $=id=>document.getElementById(id);
const conversation=$("conversation"), question=$("question"), topic=$("topic"), send=$("send");
let ready=false,busy=false,dialogueEnabled=false,dialogue={};
const workspaceButtons=[...document.querySelectorAll("[data-workspace]")];
function showWorkspace(name){
  const active=workspaceButtons.find(b=>b.dataset.workspace===name&&!b.hidden);
  if(!active)return false;
  for(const button of workspaceButtons){
    const selected=button===active;
    button.setAttribute("aria-pressed",String(selected));
    $("workspace-"+button.dataset.workspace).hidden=!selected;
  }
  return true;
}
for(const button of workspaceButtons)button.addEventListener("click",()=>{
  if(!busy&&!memoryBusy&&!insightBusy&&!dialecticalPending)showWorkspace(button.dataset.workspace);
});
function updateWelcome(){$("chat-welcome").hidden=conversation.children.length>0;}
function node(tag,text,cls){
  const el=document.createElement(tag);
  if(text!==undefined) el.textContent=text;
  if(cls) el.className=cls;
  return el;
}
function render(result,target){
  target.replaceChildren();
  const audit=result.answer_audit;
  const localAnswer=result.status==="grounded_answer"&&audit?.local_retrieval_only===true;
  const localObservation=result.pending_numeric_observation?.approved===false&&
      result.pending_numeric_observation?.truth_verified===false&&audit?.local_retrieval_only===true&&
      audit?.kind==="source_observation"&&result.evidence.length===1&&
      result.evidence[0].record_id===result.pending_numeric_observation.observation.record_id;
  if(localAnswer){
    const answer=node("div",undefined,"grounded-answer local-answer");
    answer.append(node("strong","Svar: "),node("span",result.answer));target.append(answer);
    // This is the exact reviewed suffix of the same audited evidence, not
    // a new inference or a hidden qualification. Other answers are unchanged.
    const hit=result.evidence.length===1?result.evidence[0]:null;
    const notes=hit?.citations?.map(c=>c.origin?.local_editorial_summary)||[];
    const limit=notes[0]?.reviewed_limit;
    if(typeof limit==="string"&&limit&&notes.every(n=>n?.reviewed_limit===limit&&
          Array.isArray(n.reviewed_direct_questions))&&hit.quote===result.answer+" "+limit){
      const caveat=node("p",undefined,"source-limit");
      caveat.append(node("strong","Avgrensning: "),node("span",limit));target.append(caveat);
    }

  }else if(result.status==="grounded_answer") target.append(node("h3","Svar: "+result.answer,"grounded-answer"));
  if(result.status==="grounded_comparison") target.append(node("h3","To faglige beskrivelser","grounded-answer"));
  if(result.status==="grounded_scoped_reports"){
    target.append(node("h3",Array.isArray(result.calendar_relations)?"Tidsangivelser og kildeavgrensninger":"Årstall med ulike avgrensninger","grounded-answer"),
      node("p","Forskjellige hendelser eller kildeavgrensninger er ikke automatisk motstridende.","source-limit"));
  }
  if(result.status==="grounded_conflict"){
    target.append(node("h3","Ulike kildeutsagn","grounded-answer"));
    if(Array.isArray(result.source_report_values)&&result.source_report_values.length>=2){
      target.append(node("p","Sammenligningsgrunnlag: "+result.source_report_values[0].scope,"source-limit"),
        node("p",result.source_report_values[0].kind==="named_attribution"?"Kildene navngir ulike utførere. Ingen attribusjon er valgt som den korrekte.":"Kildene oppgir forskjellige tall. Ingen av tallene er valgt som det korrekte.","source-limit"));
    }
  }
  if(audit?.format==="aha-answer-audit-v1"&&audit.source_binding_checked===true&&audit.factual_truth_verified===false){
    const labels={source_extraction:"Svar fra kildeutdrag",source_comparison:"To kildebelagte beskrivelser",source_conflict:"Ulike registrerte kildeutsagn",source_scope_comparison:"Årstall med ulike kildeavgrensninger",source_replay:"Kildegrunnlag fra tidligere svar",source_candidates:"Mulige kilder – ikke et ferdig svar",source_observation:"Rapportert tall fra én identifisert kilde",abstention:"Uavklart – ingen sikker konklusjon"};
    const panel=node("details",undefined,"answer-audit");
    panel.append(node("summary",labels[audit.kind]||"Kildekontroll"),
      node("p","Kildeidentitet og tekstutdrag er kontrollert mot det låste registeret."),
      node("p",audit.source_count+" kildeutdrag. Faktisk sannhet er ikke uavhengig verifisert."));
    if(audit.extraction_replayed)panel.append(node("p","Den avgrensede svaruttrekkingen er gjentatt."));
    if(audit.synthetic_demo)panel.append(node("p","Syntetisk demomateriale."));
    if(audit.local_retrieval_only)panel.append(node("p","Kilde godkjent bare til lokalt oppslag, ikke modelltrening."));
    target.append(panel);
  }
  const limitRows=result.reviewed_source_limits||result.reviewed_pair_limits;
  const pairLimits=audit?.local_retrieval_only===true&&audit?.kind==="source_replay"&&
    Array.isArray(limitRows)&&limitRows.length>=2&&limitRows.length<=8&&limitRows.length===result.evidence.length;
  if(pairLimits){
    // The generic limit panel deliberately replaces the message on ordinary
    // source replays. Scoped-year replies also contain the actual answer to
    // the user's scope question, so do not hide that message behind limits.
    if(Array.isArray(result.scoped_source_reports)&&result.scoped_source_reports.length===result.evidence.length){
      target.append(node("p",result.message,"source-limit"));
      for(const report of result.scoped_source_reports){
        if(typeof report.scope==="string"&&typeof report.value_text==="string"&&result.evidence.some(hit=>hit.record_id===report.record_id)){
          target.append(node("p",report.scope+": "+report.value_text,"source-limit"));
        }
      }
    }
    const panel=node("section",undefined,"source pair-limits");
    panel.append(node("h3","Hva kildene ikke avgjør"));
    for(const limit of limitRows){
      panel.append(node("strong",limit.title),node("p",limit.limit));
    }
    panel.append(node("p","Avgrensningene gir ikke i seg selv grunnlag for en ny felles konklusjon."));
    target.append(panel);
  }else if(localObservation){
    const o=result.pending_numeric_observation.observation;
    const panel=node("section",undefined,"source pending-numeric-observation");
    panel.append(node("h3","Rapportert verdi · til faglig kontroll"),node("p",result.message));
    target.append(panel);
  }else target.append(node("p",result.message));
  if(result.status==="routing_guidance"&&result.intent?.route==="memory_confirm"){
    target.closest(".turn").classList.add("memory-suggestion");
    const choice=node("button","Hent fra samtalehukommelsen");choice.type="button";
    choice.addEventListener("click",async()=>{
      if(!memorySession){showWorkspace("memory");memoryResult.textContent="Start en hukommelsesøkt først.";$("memory-open").focus();return;}
      await askMemory(result.intent.when,result.intent.subject,result.intent.field);
    });target.append(choice);
  }
  if(result.grounded?.candidates?.length){
    const list=node("ul",undefined,"candidate-sources");
    for(const candidate of result.grounded.candidates) list.append(node("li",candidate.title));
    target.append(list);
  }
  if(result.insight_dialogue){
    const insight=result.insight_dialogue;
    const panel=node("section",undefined,"source");
    panel.append(node("h3","Innsiktsøvelse · fiktive kilder"));
    for(const section of insight.sections){
      panel.append(node("strong",section.label),node("p",section.text));
    }
    if(insight.sources.length){
      const details=node("details",undefined,"answer-audit");
      details.append(node("summary","Fiktivt kildegrunnlag · "+insight.sources.length+" utdrag"));
      for(const source of insight.sources){
        const title={ "demo-prior":"Tidligere situasjon","demo-incoming":"Ny situasjon",
                      "demo-film":"Filmteam","demo-school":"Skoleteam" }[source.source_id]||"Demokilde";
        details.append(node("p",title+(source.role==="limits"?" · begrensning":"")),
          node("blockquote",source.quote));
      }
      details.append(node("p","Kildeutdragene er kontrollert. Hypotesens sannhet og kildeutdragets rolle er ikke uavhengig verifisert."));
      if(/kildegrunnlag|kildene|situasjonene/i.test(result.message))details.open=true;
      panel.append(details);
    }
    panel.append(node("p","Ikke lagret som en godkjent innsikt.","insight-audit"));
    target.append(panel);
  }
  function rationaleReferences(target, urls){
    for(const value of urls||[]){
      try{
        const url=new URL(value);
        if(url.protocol!=="https:"||url.username||url.password)continue;
        const link=node("a","Begrunnelsens kilde · "+url.hostname);
        link.href=url.href;link.target="_blank";link.rel="noopener noreferrer";
        target.append(link);
      }catch{}
    }
  }
  if(result.reviewed_contrast?.status==="reviewed_demo_contrast"){
    const c=result.reviewed_contrast;
    const panel=node("section",undefined,"reviewed-contrast");
    panel.append(node("h3","Gjennomgått forskjell · demo"),node("p",c.rationale));
    const details=node("details",undefined,"answer-audit");
    details.append(node("summary","Belegg for forskjellen"));
    for(const ref of c.evidence){
      const hit=result.evidence.find(h=>h.record_id===ref.record_id);
      if(hit)details.append(node("strong",hit.title),node("blockquote",ref.quote));
    }
    rationaleReferences(details,c.rationale_source_urls);
    details.append(node("p","Registrert begrunnelse: "+c.reviewer),
      node("p","Dette er en gjennomgått demoforbindelse, ikke en uavhengig bekreftet sannhet."));
    panel.append(details);target.append(panel);
  }
  if(result.pending_comparison?.status==="pending_local_review" && result.pending_comparison.approved===false){
    const proposal=result.pending_comparison;
    const panel=node("section",undefined,"source pending-comparison");
    panel.append(node("h3","Forslag til faglig sammenheng · ikke godkjent"),node("p",proposal.rationale));
    const details=node("details",undefined,"answer-audit");
    details.append(node("summary","Kildegrunnlag for forslaget"));
    for(const ref of proposal.evidence){
      const hit=result.evidence.find(h=>h.record_id===ref.record_id);
      if(hit)details.append(node("strong",hit.title),node("blockquote",ref.quote));
    }
    rationaleReferences(details,proposal.rationale_source_urls);
    details.append(node("p","Forslaget er en redaksjonell tolkning til vurdering, ikke et verifisert svar eller en godkjent innsikt."));
    panel.append(details);
    if(proposal.evidence_assessment && result.status==="grounded_comparison"){
      const compare=node("button","Sammenlign kildenes faktiske resultater");
      compare.type="button";
      compare.addEventListener("click",()=>{
        if(!ready||busy||memoryBusy||insightBusy)return;
        question.value="Hva er forskjellen i kildenes faktiske resultater?";
        question.focus();
      });
      panel.append(compare);
    }
    if(proposal.numeric_observations && result.status==="grounded_comparison"){
      const numeric=node("button","Regn ut forskjellen mellom kildene");
      numeric.type="button";
      numeric.addEventListener("click",()=>{
        if(!ready||busy||memoryBusy||insightBusy)return;
        question.value="Regn ut forskjellen mellom kildene";question.focus();
      });panel.append(numeric);
    }
    if(proposal.evidence_update && result.status==="grounded_comparison"){
      const third=node("button","Se hva en tredje kilde endrer");
      third.type="button";
      third.addEventListener("click",()=>{
        if(!ready||busy||memoryBusy||insightBusy)return;
        question.value="Hva endrer den tredje kilden?";question.focus();
      });panel.append(third);
    }
    if(proposal.investigation && result.status==="grounded_comparison"){
      const explore=node("button","Undersøk alternative forklaringer");
      explore.type="button";
      explore.addEventListener("click",()=>{
        if(!ready||busy||memoryBusy||insightBusy)return;
        question.value="Hvilke alternative forklaringer kan vi undersøke?";
        question.focus();
      });
      panel.append(explore);
    }
    target.append(panel);
  }
  if(result.pending_numeric_comparison?.status==="pending_local_review"&&result.pending_numeric_comparison.approved===false){
    const a=result.pending_numeric_comparison;
    const panel=node("section",undefined,"source pending-numeric-comparison");
    panel.append(node("h3","Rapporterte tall · beregnet forskjell"));
    for(const o of a.observations){
      panel.append(node("strong",o.title+" · "+o.source_revision),node("p",o.span+" · "+o.method+" · "+o.version),node("p","Mål: "+o.quantity+"; tid/område: "+o.target+"; referanse: "+o.reference));
    }
    const labels={quantity:"målt størrelse",target:"tid/område",reference:"referanse",unit:"enhet",kind:"type anslag"};
    for(const p of a.pairs){
      panel.append(node("strong",p.from_title+" / "+p.to_title),node("p",p.comparable?"Absolutt differanse: "+(p.approximate?"omtrent ":"")+p.absolute_difference.replace(".",",")+" "+p.unit_label:"Kan ikke regne ut differanse: ulik "+p.mismatch.map(x=>labels[x]||x).join(", ")));
    }
    panel.append(node("p",a.limit));target.append(panel);
  }
  if(result.pending_evidence_assessment?.status==="pending_local_review"&&result.pending_evidence_assessment.approved===false){
    const a=result.pending_evidence_assessment;
    const labels={revision:"Ulike utgaver / revisjon",different_method:"Ulike metoder",different_definition:"Ulike definisjoner",unresolved_tension:"Uavklart faglig spenning"};
    const panel=node("section",undefined,"source pending-evidence-assessment");
    panel.append(node("h3",labels[a.classification]||"Kildesammenligning"));
    for(const o of a.observations){
      panel.append(node("strong",o.title+" · "+o.source_revision),node("p",o.statement));
    }
    panel.append(node("h4","Forskjell mellom kildene"),node("p",a.comparison),
      node("h4","Hva det endrer"),node("p",a.revision),
      node("h4","Hva vi fortsatt ikke vet"),node("p",a.limit),
      node("h4","Videre kontroll"),node("p",a.next_check),
      node("p","Redaksjonell vurdering til faglig kontroll, ikke en godkjent konklusjon."));
    target.append(panel);
  }
  if(result.pending_evidence_update?.status==="pending_local_review"&&result.pending_evidence_update.approved===false){
    const a=result.pending_evidence_update;
    const panel=node("section",undefined,"source pending-evidence-update");
    panel.append(node("h3","En tredje kilde · oppdatert vurdering"),
      node("strong",a.title+" · "+a.source_revision),node("p",a.statement),
      node("h4","Sammenlignet med de to tidligere kildene"),node("p",a.comparison),
      node("h4","Hva det endrer"),node("p",a.what_changes),
      node("h4","Hva som fortsatt gjelder og er uavklart"),node("p",a.what_remains),
      node("h4","Videre kontroll"),node("p",a.next_check),
      node("p","Redaksjonell vurdering til faglig kontroll, ikke en godkjent konklusjon."));
    target.append(panel);
  }
  if(result.pending_investigation?.status==="pending_local_review"&&result.pending_investigation.approved===false){
    const investigation=result.pending_investigation;
    const panel=node("section",undefined,"source pending-investigation");
    panel.append(node("h3","To mulige forklaringer · hypotetisk undersøkelse"),
      node("p",investigation.scenario));
    for(const [i,a] of investigation.alternatives.entries()){
      panel.append(node("strong","Mulighet "+(i+1)+": "+a.hypothesis),node("p","Undersøk: "+a.observation));
    }
    panel.append(node("h4","Slik kan forklaringene skilles"),node("p",investigation.discriminator),
      node("h4","Hva vi fortsatt ikke vet"),node("p",investigation.limit),
      node("p","Redaksjonelt forslag, ikke faglig godkjent eller bekreftet konklusjon."));
    target.append(panel);
  }
  if(result.knowledge_connections){
    const c=result.knowledge_connections;
    const panel=node("section",undefined,"source");
    const labels={explains:"Forklarer",example_of:"Eksempel på",prerequisite_for:"Forutsetning for",contrasts_with:"Står i kontrast til",related_to:"Knyttet til"};
    if(c.sequence?.length){
      panel.append(node("h3","Registrert læringsrekkefølge"));
      const list=node("ol");
      for(const step of c.sequence)list.append(node("li",step.title));
      panel.append(list);
    }else if(c.items?.length){
      panel.append(node("h3",c.status==="pending_local_review"?"Faglige forbindelser til vurdering":c.status==="same_source_only"?"Andre notater fra samme kilde":c.status==="metadata_only"?"Felles kildemetadata":"Registrerte demoforbindelser"));
      for(const item of c.items){
        panel.append(node("strong",item.title));
        if(item.metadata){
          const categories=item.metadata.map(m=>m.relation==="has_source"?"Samme kilde og versjon":m.relation==="assigned_canonical_fact"?"Samme kanoniske fakta-ID":"Samme gjennomgangsgruppe");
          panel.append(node("p",categories.join(" · ")));
        }else{
          const edge=labels[item.relation]||"Registrert forbindelse";
          const direction=item.direction==="incoming"?"Andre emne → dette emnet":item.direction==="outgoing"?"Dette emnet → andre emne":"Gjensidig forbindelse";
          panel.append(node("p",c.status==="pending_local_review"?"Forslag · ikke faglig godkjent":edge+" · "+direction),node("p",item.rationale));
          rationaleReferences(panel,item.rationale_source_urls);
          if(c.status==="pending_local_review"&&item.approved===false&&result.evidence[0]?.title){
            const compare=node("button","Sammenlign fagtekstene");compare.type="button";
            compare.addEventListener("click",()=>{
              if(!ready||busy||memoryBusy||insightBusy)return;
              question.value="Sammenlign «"+result.evidence[0].title+"» og «"+item.title+"»";
              question.focus();
            });
            panel.append(compare);
          }
        }
      }
    }
    if(panel.children.length)target.append(panel);
  }
  let sourceTarget=target;
  if(result.evidence.length&&(localAnswer||localObservation||pairLimits||result.pending_numeric_comparison?.status==="pending_local_review"||(result.pending_evidence_update?.status==="pending_local_review"&&!result.source_replay_requested)||result.pending_evidence_assessment?.status==="pending_local_review"||result.pending_investigation?.status==="pending_local_review"||(audit?.local_retrieval_only===true
      &&audit?.kind==="source_replay"&&result.pending_comparison&&result.source_replay_requested===false))){
    sourceTarget=node("details",undefined,"source-details");
    sourceTarget.append(node("summary",result.evidence.length===1?"Kilde og dokumentasjon":result.evidence.length===3?"Se de tre fagtekstene":result.evidence.length===2?"Se de to fagtekstene":"Se alle fagtekstene"));
    target.append(sourceTarget);
  }
  for(const [index,hit] of result.evidence.entries()){
    const section=node("article",undefined,"source");
    const candidate=!!result.dialogue?.candidate_context;
    if(candidate)section.append(node("p","Emne "+String(index+1),"footnote"));
    section.append(node("h3",hit.title));
    const scopedReport=result.scoped_source_reports?.find(x=>x.record_id===hit.record_id);
    if(scopedReport&&typeof scopedReport.value_text==="string"&&typeof scopedReport.scope==="string"){
      section.append(node("strong",(["calendar_interval","calendar_decade","calendar_century"].includes(scopedReport.kind)?"Tidsangivelse: ":"Årstall: ")+scopedReport.value_text,"source-polarity"),
        node("p","Avgrensning: "+scopedReport.scope,"source-limit"));
    }
    const reportValue=result.source_report_values?.find(x=>x.record_id===hit.record_id);
    if(reportValue&&typeof reportValue.value_text==="string"&&typeof reportValue.unit==="string"){
      section.append(node("strong",reportValue.kind==="named_attribution"?"Kildens oppgitte utfører: "+reportValue.value_text:"Kildens oppgitte verdi: "+reportValue.value_text+" "+reportValue.unit,"source-polarity"));
    }
    const polarity=result.source_polarities?.find(x=>x.record_id===hit.record_id);
    if(polarity?.answer==="Ja."||polarity?.answer==="Nei.")section.append(node("strong",polarity.answer==="Ja."?"Kilden bekrefter":"Kilden motsier","source-polarity"));
    section.append(node("p",hit.quote));
    if(result.status==="sources_found"&&audit?.local_retrieval_only===true
        &&hit.citations.length&&hit.citations.every(ref=>ref.origin?.local_editorial_summary?.reviewed_paragraph===true)){
      const choose=node("button","Spør om emnet");
      choose.type="button";
      choose.addEventListener("click",()=>{
        if(!ready||busy||memoryBusy||insightBusy)return;
        question.value="Forklar "+hit.title;
        question.focus();
      });
      section.append(choose);
    }
    for(const ref of hit.citations){
      try{
        const url=new URL(ref.url);
        if(url.protocol!=="https:"||url.username||url.password) continue;
        const link=node("a","Kilde · "+url.hostname+" · "+ref.revision);
        link.href=url.href;link.target="_blank";link.rel="noopener noreferrer";
        section.append(link);
      }catch{}
      if(ref.origin?.local_editorial_summary){
        section.append(node("p","Redaksjonelt sammendrag, ikke eksternt ordrett sitat."),
          node("p","Kildested: "+ref.origin.local_editorial_summary.source_locator));
      }
      const localLegacy=ref.origin?.local_reviewed_legacy_claims;
      const registered=ref.origin?.registered_claim_sources||localLegacy?.claims;
      if(Array.isArray(registered)&&registered.length){
        const details=node("details",undefined,"registered-fagverk-sources");
        details.append(node("summary",localLegacy?"Fagkilder gjennomgått for lokalt oppslag":"Registrerte fagkilder for hele avsnittet"),
          node("p",localLegacy?"Lokalt redaksjonelt gjennomgåtte eldre kildehenvisninger; ikke en uavhengig sannhetskontroll.":"Kildene er registrert i Fagverket. De er ikke uavhengig kontrollert av dette svaret."));
        for(const claim of registered){
          const group=node("div",undefined,"registered-claim");
          group.append(node("strong","Påstand "+claim.claim_id));
          for(const source of claim.sources||[]){
            try{
              const u=new URL(source.url);
              if(u.protocol!=="https:"||u.username||u.password)continue;
              const a=node("a",source.label+" · "+source.publisher);
              a.href=u.href;a.target="_blank";a.rel="noopener noreferrer";
              group.append(a);if(source.source_location)group.append(node("p",source.source_location));
            }catch{}
          }
          details.append(group);
        }
        section.append(details);
      }
    }
    sourceTarget.append(section);
  }
  if(result.review){
    const panel=node("details",undefined,"answer-audit");
    panel.append(node("summary","Dine observasjoner · "+result.review.sources.length));
    for(const text of result.review.sources)panel.append(node("p",text));
    for(const rule of result.review.hypotheses)panel.append(node("p","Mulig regel · "+rule.hypothesis+" "+rule.falsifier));
    panel.append(node("p","Opplysningene er ikke verifisert. Skriv «Ny påstand» for å bytte tema."));
    target.append(panel);
  }
  if(result.paragraph?.parts?.length){
    const panel=node("details",undefined,"answer-audit");
    panel.append(node("summary","Utsagn i teksten · "+result.paragraph.parts.length));
    for(const [index,part] of result.paragraph.parts.entries()){
      const step=result.paragraph.revisions?.[index];
      if(step) panel.append(node("strong","Utsagn "+(index+1)+" · Samlet vurdering etter utsagnet · "+step.overall));
      panel.append(node("p",(part.speaker||"Uten navngitt kilde")+" · "+part.label),
        node("blockquote",part.quote));
    }
    panel.append(node("p",result.paragraph.exercise==="årsak" ? "Regelbasert tekstøvelse. Kildene er ikke kontrollert." : "Regelbasert tekstøvelse. Ingen åpningstider er slått opp."));
    target.append(panel);
  }
  if(result.comparison && result.exercise_source){
    const c=result.comparison;
    const panel=node("details",undefined,"answer-audit");
    panel.append(node("summary","Grunnlag for sammenligningen"),
      node("p",result.exercise_source.quote),
      node("p","Relevante observasjoner: "+c.matches+". Personens utsagn teller ikke som en kilde."));
    const notes={matched:"Micro ga samme vurdering som reglene.",
      rejected:"Forslaget fra Micro ble forkastet. Vurderingen bygger på reglene.",
      unavailable:"Micro var ikke tilgjengelig for denne vurderingen.",
      invalid:"Micro ga et ugyldig svar. Vurderingen bygger på reglene."};
    if(notes[c.model])panel.append(node("p",notes[c.model]));
    target.append(panel);
  }
  const draft=result.experimental_generation;
  if(draft){
    const block=node("div",undefined,"draft");
    const tooLong=draft.status==="context_too_long";
    const invalid=draft.valid_utf8===false;
    const blank=typeof draft.text!=="string"||!draft.text.trim();
    block.dataset.outcome=tooLong?"context_limit":invalid?"invalid":blank?"empty":"unverified";
    block.append(node("strong","Eksperimentell modelltekst – ikke faktasjekket"));
    block.append(node("p",tooLong?"Kilden og spørsmålet får ikke plass i modellens kontekstvindu.":
      invalid?"Modellen genererte ugyldige språktegn.":
      blank?"Micro ga ingen tekst til dette spørsmålet.":draft.text));
    target.append(block);
  }
}
async function init(){
  try{
    const response=await fetch("/api/info",{cache:"no-store"});
    if(!response.ok) throw new Error();
    const info=await response.json();
    $("mode").textContent=info.mode==="demo"?
      "Demomodus – syntetiske testkilder, ikke AHA-produksjonsdata.":info.mode==="local_retrieval_only"?
      "Lokalt kildeoppslag · ingen modelltrening eller deling":"Godkjent kildekorpus · lokal tilgang";
    if(info.access_mode==="private_beta"){
      document.querySelector(".header-right .version").textContent="Privat beta · testdata";
      $("mode").textContent="Privat beta · syntetiske testkilder · ingen permanent lagring.";
    }
    dialogueEnabled=info.dialogue_enabled===true;
    $("dialogue-help").hidden=!dialogueEnabled;
    if(info.mode==="local_retrieval_only"){
      $("chat-intro").textContent="Spør om fag og begreper. AHA viser hva de gjennomgåtte kildene kan fortelle, og skiller sikre oppslag fra forbindelsesforslag.";
      $("question-note").textContent="Still et spørsmål til de lokale fagtekstene. Du kan følge opp med nye spørsmål eller be om kilden.";
      $("question").placeholder="Hva vil du forstå?";
      $("topic").placeholder="F.eks. tittelen på en fagtekst";
      const help=$("dialogue-help");
      help.replaceChildren(node("summary","Fortsett et kildebelagt spørsmål"),
        node("p","Spør om et begrep, sammenlign to begreper, eller følg opp med «Hva er begrensningen?», «Vis kilden» eller «Vis andre notater fra samme kilde». Dersom en lokal forslagsliste er tilkoblet, kan du be om «Vis foreslåtte faglige forbindelser». AHA kontrollerer samme kilde på nytt. Ukjente årsaker avvises; ingen modelltekst eller demoøvelse."));
    }
    if(dialogueEnabled&&info.insight_demo_available){
      $("dialogue-help").append(node("p","Prøv «Vis en innsikt», «Vis en tverrfaglig innsikt» eller spør hva innsikten bygger på. Demokilder, ingen permanent lagring."));
    }
    $("logout").hidden=info.browser_session!==true;
    $("draft-option").hidden=!info.draft_available;
    $("insight-panel").hidden=!info.insight_demo_available;
    $("dialectical-panel").hidden=!info.insight_demo_available;
    $("reading-panel").hidden=!info.reading_demo_available;
    document.querySelector('[data-workspace="reading"]').hidden=!info.reading_demo_available;
    document.querySelector('[data-workspace="insight"]').hidden=!info.insight_demo_available;
    ready=true;send.disabled=false;
  }catch{$("mode").textContent="Kunnskapsmotoren er utilgjengelig.";}
}
$("clear").addEventListener("click",async()=>{
  if(busy||memoryBusy||insightBusy) return;
  busy=true;send.disabled=true;$("clear").disabled=true;
  try{
    if(!(await closeMemory()))return;
    dialogue={};conversation.replaceChildren();updateWelcome();showWorkspace("chat");$("insight-result").replaceChildren();resetDialectical();
    $("reading-result").replaceChildren();$("reading-source").value="";$("reading-question").value="";$("reading-mode").value="reference";
    question.value="";topic.value="";$("draft").checked=false;question.focus();
  }finally{busy=false;send.disabled=!ready;$("clear").disabled=false;}
});
$("ask").addEventListener("submit",async event=>{
  event.preventDefault();
  const text=question.value.trim();
  const scope=topic.value.trim();
  if(!ready||busy||memoryBusy||insightBusy||!text) return;
  busy=true;send.disabled=true;$("clear").disabled=true;
  clearContextButtons();
  const turn=node("article",undefined,"turn"), reply=node("div",undefined,"response");
  turn.append(node("p",text+(scope?"\nEmne: "+scope:""),"user"),reply);
  reply.append(node("p","Søker i kildene …"));
  conversation.append(turn);updateWelcome();question.value="";
  try{
    const response=await fetch("/api/ask",{method:"POST",headers:{
      "Content-Type":"application/json","X-AHA-Request":"1"},
      body:JSON.stringify({question:text,topic:scope,...(dialogueEnabled?{dialogue}:{}),draft:!$("draft-option").hidden&&$("draft").checked})});
    const result=await response.json();
    if(!response.ok){reply.replaceChildren(node("p",result.error||"Forespørselen mislyktes.","error"));return;}
    dialogue=result.dialogue||{};
    render(result,reply);
  }catch{reply.replaceChildren(node("p","Kunne ikke koble til lokal kunnskapsmotor.","error"));}
  finally{busy=false;send.disabled=false;$("clear").disabled=false;question.focus();}
});
$("logout").addEventListener("click",async()=>{
  if(busy||memoryBusy||insightBusy)return;
  busy=true;$("logout").disabled=true;send.disabled=true;
  try{
    const response=await fetch("/api/logout",{method:"POST",headers:{"X-AHA-Request":"1"},cache:"no-store"});
    if(!response.ok)throw new Error();
    dialogue={};conversation.replaceChildren();question.value="";topic.value="";
    memorySession=null;
    location.replace("/login");
  }catch{$("mode").textContent="Utlogging kunne ikke bekreftes. Prøv igjen.";}
  finally{busy=false;$("logout").disabled=false;send.disabled=!ready;}
});
window.addEventListener("pageshow",event=>{
  if(event.persisted&&!$("logout").hidden)location.reload();
});
init();

let memorySession=null,memoryBusy=false;
const memoryResult=$("memory-result"), memoryControls=$("memory-controls");
async function memoryRequest(data){
  const response=await fetch("/api/memory",{method:"POST",cache:"no-store",
    headers:{"Content-Type":"application/json","X-AHA-Request":"1"},body:JSON.stringify(data)});
  const result=await response.json();
  if(!response.ok)throw Error(result.error||"Kunne ikke behandle forespørselen.");
  return result;
}
function clearContextButtons(){
  for(const controls of conversation.querySelectorAll(".memory-followup-actions"))controls.remove();
}
function purgeMemoryTurns(){
  clearContextButtons();
  for(const turn of conversation.querySelectorAll(".memory-turn,.memory-suggestion"))turn.remove();
  updateWelcome();
}
function resetMemory(){
  purgeMemoryTurns();
  memorySession=null;
  memoryControls.hidden=true;
  $("memory-open").hidden=false;
  for(const field of ["subject","field","value","excerpt"])$("memory-"+field).value="";
  $("memory-confirm").checked=false;
  memoryResult.replaceChildren();
}
function memoryStatus(result){
  const messages={remembered:"Opplysningen er lagret i økten.",corrected:"Opplysningen er korrigert.",
    unchanged:"Opplysningen er allerede registrert.",needs_confirmation:"Bruk Korriger for å erstatte en opplysning.",
    not_found:"Ingen registrert opplysning.",removed_from_session:"Opplysningen og historikken er fjernet fra økten.",
    capacity_reached:"Hukommelseskapasiteten er nådd.",session_capacity:"For mange åpne økter."};
  memoryResult.replaceChildren();
  if(result.status==="session_missing"){
    resetMemory();memoryResult.textContent="Økten finnes ikke lenger.";return;
  }
  if(result.status==="recorded_user_statement"){
    memoryResult.append(node("strong",result.value),node("p",result.source_excerpt),
      node("p",result.superseded?"Opprinnelig · erstattet":"Gjeldende"),
      node("p","Registrert brukeropplysning, ikke et verifisert faktum.","footnote"));
  }else if(result.status==="history"){
    for(const e of result.events){
      memoryResult.append(node("p",e.turn+" · "+e.value+(e.superseded?" · erstattet":" · gjeldende")),node("p",e.source_excerpt,"footnote"));
    }
    if(!result.events.length)memoryResult.textContent="Ingen historikk.";
  }else memoryResult.textContent=messages[result.status]||"Forespørsel behandlet.";
}
async function closeMemory(){
  if(memoryBusy)return false;
  if(!memorySession){resetMemory();return true;}
  memoryBusy=true;
  try{
    const r=await memoryRequest({action:"close",session:memorySession});
    if(!["closed","session_missing"].includes(r.status))throw Error("Økten kunne ikke tømmes.");
    resetMemory();return true;
  }catch(e){memoryResult.textContent=e.message;return false;}
  finally{memoryBusy=false;}
}
$("memory-open").addEventListener("click",async()=>{
  if(busy||insightBusy||memoryBusy||memorySession)return;
  memoryBusy=true;
  try{
    const r=await memoryRequest({action:"open"});
    if(r.status!=="opened"){memoryStatus(r);return;}
    memorySession=r.session;memoryControls.hidden=false;$("memory-open").hidden=true;
    memoryResult.textContent="Lokal hukommelsesøkt startet.";
  }catch(e){memoryResult.textContent=e.message;}
  finally{memoryBusy=false;}
});
for(const button of document.querySelectorAll("[data-memory]")){
  button.addEventListener("click",async()=>{
    if(busy||insightBusy||memoryBusy)return;
    const action=button.dataset.memory;
    if(action==="close"){if(await closeMemory())memoryResult.textContent="Økten er tømt.";return;}
    if(memoryBusy||!memorySession)return;
    if(action==="ask-current"||action==="ask-original"){
      await askMemory(action==="ask-current"?"current":"original");return;
    }
    const data={session:memorySession,subject:$("memory-subject").value,field:$("memory-field").value};
    if(action==="save"||action==="replace"){
      Object.assign(data,{action:"save",value:$("memory-value").value,source_excerpt:$("memory-excerpt").value,
        confirmed:$("memory-confirm").checked,replace:action==="replace"});
    }else if(action==="current"||action==="original"){
      Object.assign(data,{action:"recall",when:action});
    }else if(action==="forget"){
      Object.assign(data,{action:"forget",confirmed:$("memory-confirm").checked});
    }else data.action="history";
    memoryBusy=true;$("memory-confirm").checked=false;
    try{
      const result=await memoryRequest(data);memoryStatus(result);
      if(result.status==="corrected")purgeMemoryTurns();
      if(result.status==="removed_from_session"){
        purgeMemoryTurns();
        $("memory-value").value="";$("memory-excerpt").value="";
      }
    }catch(e){memoryResult.textContent=e.message;}
    finally{memoryBusy=false;}
  });
}


async function askMemory(when,selectedSubject=null,selectedField=null,followup=null){
  if(!ready||busy||memoryBusy||insightBusy||!memorySession)return;
  const subject=selectedSubject??$("memory-subject").value.trim(),field=selectedField??$("memory-field").value.trim();
  clearContextButtons();
  if(!subject||!field){memoryResult.textContent="Velg emne og egenskap først.";return;}
  memoryBusy=true;busy=true;send.disabled=true;$("clear").disabled=true;
  const turn=node("article",undefined,"turn memory-turn"),reply=node("div",undefined,"response");
  turn.append(node("p",followup?.question??("Hukommelsesspørsmål · "+subject+" · "+field+
    (when==="current"?" · gjeldende":" · opprinnelig")),"user"),reply);
  reply.append(node("p","Henter registrert opplysning …"));
  conversation.append(turn);updateWelcome();showWorkspace("chat");
  try{
    const response=await fetch("/api/ask",{method:"POST",cache:"no-store",
      headers:{"Content-Type":"application/json","X-AHA-Request":"1"},
      body:JSON.stringify(followup?{memory_followup:{session:memorySession,...followup}}:
        {memory_query:{session:memorySession,subject,field,when}})});
    const result=await response.json();
    if(!response.ok)throw Error(result.error||"Kunne ikke hente hukommelsen.");
    if(result.status==="memory_session_missing"){
      resetMemory();memoryResult.textContent="Økten finnes ikke lenger.";return;
    }
    reply.replaceChildren(node("p","Samtalehukommelse","memory-label"));
    if(result.status==="memory_answer"){
      reply.append(node("h3",result.answer,"grounded-answer"),
        node("p",result.memory.source_excerpt,"memory-quote"),
        node("p","Registrering "+result.memory.turn+
          (result.memory.superseded?" · erstattet":" · gjeldende"),"footnote"));
      if(typeof result.context_anchor==="string"){
        const controls=node("div",undefined,"actions memory-followup-actions");
        for(const [next,label] of [["current","Hva er det nå?"],["original","Hva var det opprinnelig?"]]){
          const button=node("button",label);button.type="button";
          button.addEventListener("click",()=>askMemory(next,result.memory.subject,result.memory.field,
              {anchor:result.context_anchor,question:label}));controls.append(button);
        }
        reply.append(controls);
      }
    }
    reply.append(node("p",result.message));
    turn.scrollIntoView({block:"nearest"});
  }catch(e){reply.replaceChildren(node("p",e.message,"error"));}
  finally{memoryBusy=false;busy=false;send.disabled=!ready;$("clear").disabled=false;}
}


let insightBusy=false;
$("insight-run").addEventListener("click",async()=>{
  if(!ready||busy||memoryBusy||insightBusy||$("insight-panel").hidden)return;
  insightBusy=true;
  $("insight-run").disabled=true;send.disabled=true;$("clear").disabled=true;
  const target=$("insight-result");
  target.replaceChildren(node("p","Henter lokal innsiktsdemo …"));
  try{
    const response=await fetch("/api/insight-demo",{method:"POST",cache:"no-store",
      headers:{"Content-Type":"application/json","X-AHA-Request":"1"},
      body:JSON.stringify({action:"preview"})});
    const data=await response.json();
    if(!response.ok||data.mode!=="synthetic"||data.canonical_write!==false||
        data.review_required!==true||data.audit.truth_verified!==false)throw Error();
    const fragment=document.createDocumentFragment();
    fragment.append(node("p","Syntetisk eksempel · ikke verifisert faglig innsikt","memory-label"),
      node("h3","Mulig felles prinsipp"));
    for(const side of [data.worksheet.connection.left,data.worksheet.connection.right]){
      const section=node("article",undefined,"source");
      section.append(node("h3",side.domain),node("p",side.insight),node("p","Fiktivt kildebelegg:"));
      for(const anchor of side.anchors)section.append(node("p",anchor.quote));
      fragment.append(section);
    }
    fragment.append(node("h3","Konkurrerende hypoteser"));
    for(const hypothesis of data.worksheet.hypotheses){
      const section=node("article",undefined,"insight-hypothesis");
      section.append(node("strong",hypothesis.claim),node("p","Forventning: "+hypothesis.prediction),
        node("p","Mulig motbevis: "+hypothesis.falsifier),node("p","Begrensning: "+hypothesis.limitations));
      fragment.append(section);
    }
    fragment.append(node("h3","Betinget resonnement"));
    const list=node("ol",undefined,"insight-steps");
    for(const step of data.reasoning.trace){
      const label=step.status==="conditional_derivation"?"Betinget slutning":step.status==="source_bound_assignment"?"Oppgitt premiss":"Uavklart";
      const li=node("li",label+" · "+step.atom);
      if(step.assumption)li.append(node("p",step.assumption));
      list.append(li);
    }
    fragment.append(list,node("p","Strukturell kontroll: bestått. Faglig sannhet er ikke verifisert.","insight-audit"),
      node("p","Ingen modellgenerering, lagring eller bruk av samtalehukommelsen.","footnote"));
    target.replaceChildren(fragment);
  }catch{target.replaceChildren(node("p","Innsiktsdemoen kunne ikke vises.","error"));}
  finally{insightBusy=false;$("insight-run").disabled=false;send.disabled=!ready;$("clear").disabled=false;}
});


// Shared busy lock with insight preview: clearing and memory actions
// cannot race a reading request. A reading result never enters chat history.
const readingResult=$("reading-result");
function readingReset(){
  readingResult.replaceChildren();
}
$("reading-mode").addEventListener("change",()=>{
  $("reading-source").value="";$("reading-question").value="";readingReset();
});
for(const id of ["reading-source","reading-question"])$(id).addEventListener("input",readingReset);
$("reading-example").addEventListener("click",()=>{
  if(busy||memoryBusy||insightBusy)return;
  const ref=$("reading-mode").value==="reference";
  $("reading-source").value=ref?"Først nevnes gutten. Deretter nevnes jenta.":"[p:Ada] fant [o:boken]. [p:Jon] tok [o:koppen].";
  $("reading-question").value=ref?"Hva viser «hun» til i denne fiktive listen?":"Hvem fant?";
  readingReset();
});
$("reading-run").addEventListener("click",async()=>{
  if(!ready||busy||memoryBusy||insightBusy||$("reading-panel").hidden)return;
  const payload={mode:$("reading-mode").value,source:$("reading-source").value,question:$("reading-question").value};
  if(!payload.source.trim()||!payload.question.trim()){
    readingResult.textContent="Legg inn en fiktiv tekst og et spørsmål.";return;
  }
  insightBusy=true;send.disabled=true;$("clear").disabled=true;
  const controls=["reading-mode","reading-source","reading-question","reading-example","reading-run"];
  for(const id of controls)$(id).disabled=true;
  readingResult.textContent="Undersøker teksten …";
  try{
    const response=await fetch("/api/reading-demo",{method:"POST",cache:"no-store",
      headers:{"Content-Type":"application/json","X-AHA-Request":"1"},body:JSON.stringify(payload)});
    const data=await response.json();
    if(!response.ok||data.format!=="aha-reading-lab-v1"||data.truth_verified!==false||
      data.synthetic_only!==true||data.canonical_write!==false||data.model_called!==false)throw Error();
    const messages={reference_candidate:"Referansekandidat",source_candidate:"Svarutdrag i øvelsen",
      ambiguous:"Tvetydig – flere mulige svar",unresolved:"Uavklart – ingen entydig referanse",
      unsupported:"Tekstformen eller spørsmålet støttes ikke",not_in_source:"Ingen støtte i teksten"};
    readingResult.replaceChildren(node("strong",messages[data.status]||"Uavklart"));
    if(data.answer!==null)readingResult.append(node("p",data.answer,"grounded-answer"));
    for(const evidence of data.evidence)readingResult.append(node("p",evidence.quote,"memory-quote"),
      node("p",evidence.kind==="original_substring"?"Ordrett utdrag":"Visningssitat uten øvelsesmarkører","footnote"));
    readingResult.append(node("p","Avgrenset syntetisk lesetest – ikke verifisert faglig sannhet.","footnote"));
  }catch{readingResult.textContent="Leselab kunne ikke behandle forespørselen.";}
  finally{for(const id of controls)$(id).disabled=false;
    insightBusy=false;send.disabled=!ready;$("clear").disabled=false;}
});

let dialecticalData=null,dialecticalEpoch=0,dialecticalPending=false;
const encounteredSources=new Set();
function resetDialectical(){
  dialecticalEpoch++;dialecticalPending=false;encounteredSources.clear();dialecticalData=null;
  $("dialectical-reading").replaceChildren();$("dialectical-reading").hidden=true;
  $("dialectical-repeat").hidden=false;$("dialectical-repeat").disabled=false;
  $("dialectical-run").disabled=false;
  $("dialectical-card").replaceChildren();$("dialectical-card").hidden=true;
  $("dialectical-status").textContent="Prøv hvordan en ny tanke kan utfordre en tidligere innsikt.";
  $("dialectical-run").hidden=false;
}
async function encounterSource(sourceId){
  if(!ready||$("dialectical-panel").hidden||dialecticalPending||encounteredSources.has(sourceId)||dialecticalData)return;
  const epoch=dialecticalEpoch;dialecticalPending=true;
  $("dialectical-run").disabled=true;$("dialectical-repeat").disabled=true;
  $("dialectical-status").textContent="Undersøker fiktiv ny kunnskap …";
  try{
    const res=await fetch("/api/insight-demo",{method:"POST",cache:"no-store",
      headers:{"Content-Type":"application/json","X-AHA-Request":"1"},
      body:JSON.stringify({action:"knowledge-encounter",source_id:sourceId})});
    const event=await res.json();
    if(epoch!==dialecticalEpoch)return;
    if(!res.ok||event.format!=="aha-dialectical-knowledge-event-v1"||event.mode!=="synthetic"||
      event.event?.source_id!==sourceId||event.event?.origin!=="approved_source"||
      event.model_called!==false||event.canonical_write!==false||event.persistent_write!==false||event.truth_verified!==false)throw Error();
    encounteredSources.add(sourceId);
    $("dialectical-reading").replaceChildren(node("p",event.event.source_text));$("dialectical-reading").hidden=false;
    if(event.insight===null){$("dialectical-status").textContent="Ingen ny innsikt – kilden tilfører ingen vesentlig ny forståelse.";$("dialectical-repeat").hidden=true;return;}
    const d=event.insight;
    if(!res.ok||d.format!=="aha-dialectical-chat-demo-v1"||d.mode!=="synthetic"||d.reviewer!=="authored_demo"||
       d.model_called!==false||d.truth_verified!==false||d.canonical_write!==false||d.persistent_write!==false||
       d.discussion.trigger_ingest!==false||d.proposal.request_id!==d.discussion.request_id)throw Error();
    dialecticalData=d;
    const p=d.proposal,card=$("dialectical-card");
    card.replaceChildren(node("p","Fiktivt innsiktsforslag · skrevet for demoen","memory-label"),
      node("h3",p.contribution),node("p",p.open_question));
    const actions=node("div",undefined,"actions");
    const discuss=node("button","Tenk videre"),dismiss=node("button","Avvis");
    discuss.type=dismiss.type="button";discuss.id="dialectical-discuss";dismiss.id="dialectical-dismiss";
    discuss.addEventListener("click",()=>{
      if(!dialecticalData||busy||memoryBusy||insightBusy)return;
      const x=dialecticalData.discussion;
      const turn=node("article",undefined,"turn dialectical-turn"),body=node("div",undefined,"response");
      turn.append(node("p","Videre tenkning · fiktivt eksempel","memory-label"),body);
      body.append(node("h3",x.proposal.contribution),node("p",x.conversation_goal));
      for(const [label,side] of [["Tidligere innsikt",x.prior],["Ny kunnskap",x.incoming]]){
        const section=node("details");section.append(node("summary",label),node("p",side.claim));
        for(const e of side.evidence)section.append(node("p",e.quote,"memory-quote"));
        body.append(section);
      }
      body.append(node("p",x.proposal.uncertainty,"footnote"),node("h3",x.question),
        node("p","Dette er et åpent refleksjonsspørsmål. Ingen AI-samtale er startet automatisk.","footnote"),
        node("p","Du kan spørre «Hva bygger innsikten på?» eller «Hva er usikkert?». Dette er en lokal øvelse uten modellgenerering.","footnote"));
      addReflectionControls(body,x);
      if(dialogueEnabled){dialogue={insight_mode:"dialectical"};topic.value="";}
      conversation.append(turn);updateWelcome();showWorkspace("chat");card.hidden=true;card.replaceChildren();
      $("dialectical-status").textContent="Innsikten er åpnet i samtalen.";
      turn.scrollIntoView({block:"nearest"});
    });
    dismiss.addEventListener("click",()=>{
      if(!dialecticalData||busy||memoryBusy||insightBusy)return;
      card.hidden=true;card.replaceChildren();
      $("dialectical-status").textContent="Forslaget er avvist for denne økten.";
    });
    actions.append(discuss,dismiss);card.append(actions);card.hidden=false;
    $("dialectical-run").hidden=true;$("dialectical-repeat").hidden=true;$("dialectical-status").textContent="Ett forslag til videre tenkning";
  }catch{if(epoch===dialecticalEpoch)$("dialectical-status").textContent="Innsiktsforslaget kunne ikke vises.";}
  finally{if(epoch===dialecticalEpoch){dialecticalPending=false;$("dialectical-run").disabled=false;$("dialectical-repeat").disabled=false;}}
}
$("dialectical-run").addEventListener("click",()=>encounterSource("film-reading"));
$("dialectical-repeat").addEventListener("click",()=>encounterSource("repeat-reading"));

function addReflectionControls(target,x){
  const detail=node("details");detail.id="reflection-editor";
  detail.append(node("summary","Bearbeid innsikten selv"),node("p","Ditt lokale refleksjonsutkast. Ingen modell eller permanent lagring.","footnote"));
  const form=node("form");form.id="reflection-form";
  const select=node("select");select.id="reflection-outcome";
  for(const [value,label] of [["unresolved","La spørsmålet stå åpent"],["retain","Behold tidligere innsikt"],["revise","Revider innsikten"]]){
    const o=node("option",label);o.value=value;select.append(o);
  }
  const label=node("label","Hva vil du gjøre?");label.htmlFor=select.id;form.append(label,select);
  const fields={};
  for(const [key,title,value] of [
    ["claim","Din reviderte innsikt",x.proposal.contribution],
    ["preserved","Hva holder fortsatt?",""],
    ["changed","Hva utfordres eller endres?",""],
    ["alternative","Hvilken annen forklaring er mulig?",""],
    ["open_question","Hva bør undersøkes videre?",x.question]]){
    const wrapper=node("div");const l=node("label",title),t=node("textarea");
    t.id="reflection-"+key;l.htmlFor=t.id;t.rows=2;t.maxLength=1200;t.required=true;t.value=value;
    wrapper.append(l,t);form.append(wrapper);fields[key]={wrapper,t};
  }
  function toggle(){
    const revise=select.value==="revise";
    fields.claim.wrapper.hidden=!revise;fields.claim.t.required=revise;
  }
  select.addEventListener("change",toggle);toggle();
  const submit=node("button","Vis refleksjonsutkast");submit.type="submit";
  const result=node("div");result.id="reflection-result";result.setAttribute("role","status");
  form.append(submit,result);detail.append(form);target.append(detail);
  form.addEventListener("submit",async event=>{
    event.preventDefault();if(busy||memoryBusy||insightBusy||!dialecticalData)return;
    insightBusy=true;send.disabled=true;$("clear").disabled=true;submit.disabled=true;
    const outcome=select.value;
    const reflection={request_id:x.request_id,outcome,claim:outcome==="revise"?fields.claim.t.value:null};
    for(const k of ["preserved","changed","alternative","open_question"])reflection[k]=fields[k].t.value;
    result.textContent="Kontrollerer kildegrunnlaget …";
    try{
      const res=await fetch("/api/insight-demo",{method:"POST",cache:"no-store",
        headers:{"Content-Type":"application/json","X-AHA-Request":"1"},
        body:JSON.stringify({action:"dialectical-reflect",reflection})});
      const d=await res.json();
      if(!res.ok||d.format!=="aha-dialectical-chat-reflection-v1"||d.request_id!==x.request_id||
        d.author!=="user_draft"||d.model_called!==false||d.canonical_write!==false||
        d.persistent_write!==false||d.truth_verified!==false||d.trigger_ingest!==false)throw Error();
      const [original,revised]=d.history.history;
      result.replaceChildren(node("h3","Ditt refleksjonsutkast"),node("p","Tidligere: "+original.claim),
        node("p","Utkast: "+revised.claim),node("p","Bevart: "+revised.preserved),
        node("p","Endring eller spenning: "+revised.changed),node("p","Alternativ: "+revised.alternative),
        node("p","Videre spørsmål: "+revised.open_question),
        node("p","Ikke en verifisert innsikt. Ingen automatisk lagring.","footnote"));
    }catch{result.textContent="Utkastet kunne ikke kontrolleres. Sjekk at alle felter er fylt ut og at en revisjon faktisk endrer innsikten.";}
    finally{insightBusy=false;send.disabled=!ready;$("clear").disabled=false;submit.disabled=false;}
  });
}

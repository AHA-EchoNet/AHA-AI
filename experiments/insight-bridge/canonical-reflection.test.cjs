"use strict";
// AHA AI cross-repository contract, not a second reflection implementation.
// No model, application storage or actual user records.
const test=require("node:test"),assert=require("node:assert/strict"),vm=require("node:vm"),fs=require("node:fs"),path=require("node:path");
const {verify}=require("./canonical-quality.cjs");
const {webcrypto}=require("node:crypto");
const root=process.env.AHA_CANONICAL_QUALITY_ROOT;
const modules=["ahaInsightRelationClassifierV2","ahaPersonalRetrieval","ahaDialecticalSourceBridge",
  "ahaDialecticalComparison","ahaDialecticalReview","ahaDialecticalLocalPilot","ahaDialecticalReflectionSession","ahaDialecticalWatch"];
function fixture(){
  const base=verify(root),context={console,crypto:webcrypto,TextEncoder,Uint8Array};context.window=context;vm.createContext(context);
  for(const name of modules)vm.runInContext(fs.readFileSync(path.join(base,"js",name+".js"),"utf8"),context);
  const prior="Faste rammer svekker kreativ utforskning.";
  const texts=["Faste rammer styrker kreativ utforskning.","Faste rammer styrker kreativ utforskning når lydvalgene er frie."];
  const sources=texts.map((text,i)=>({id:"src-"+i,source_app:"aha_notes",source_type:"note",content_type:"text",
    text,user_created:true,meta:{note_id:"note-"+i}}));
  const notes=texts.map((text,i)=>({id:"note-"+i,last_source_event_id:"src-"+i,text}));
  const rows=[{id:"prior",sourceId:"prior-insight",sourceType:"insight",text:prior,status:"approved",local_only:true,consent:{useForKnowledge:true}},
    ...texts.map((text,i)=>({id:"corpus-"+i,sourceId:"note-"+i,source:"aha_notes",sourceType:"note",text,status:"approved",local_only:true,consent:{useForKnowledge:true}}))];
  const listeners=new Map(),target={addEventListener(n,f){if(!listeners.has(n))listeners.set(n,new Set());listeners.get(n).add(f);},
    removeEventListener(n,f){listeners.get(n)?.delete(f);}};
  const pilot=context.AHADialecticalLocalPilot.create({target,getCorpus:()=>({loadCorpus:()=>rows}),
    getSources:()=>({loadSourceEvents:()=>sources}),getNotes:()=>({load:()=>notes}),
    getMemory:()=>({summarizeMemory:()=>({confirmedClaims:[]})})});
  const reflection=context.AHADialecticalReflectionSession.create({pilot});
  const selection={claim_ids:[],corpus_ids:["prior"]};
  const decision={relation:"new_condition",reason:"Ulike muligheter for utforskning.",uncertainty:"Ingen sikker årsak.",
    incoming_quote:texts[0],contribution:"Virkningen av rammer kan avhenge av handlingsrommet.",preserved:"Rammer kan ha betydning.",
    changed:"Virkningen er ikke nødvendigvis ensrettet.",alternative:"Gruppene kan ha ulik erfaring.",
    open_question:"Hvilke valg er åpne?"};
  const watch=context.AHADialecticalWatch.create({pilot});
  return {pilot,reflection,watch,selection,decision,rows,notes,sources,listeners};
}
test("AHA AI can consume exactly the same local reflection continuation and canonical source validator",()=>{
  const h=fixture(),before=JSON.stringify([h.rows,h.notes,h.sources]);
  try{
    const first=h.pilot.inspect("src-0",h.selection).packets[0];
    assert.ok(first);const id=h.reflection.save(first,h.decision);
    const next=h.pilot.inspect("src-1",h.selection).packets[0];
    assert.ok(next);const previous=h.reflection.contextFor(next);
    assert.equal(previous.id,id);assert.equal(previous.draft.open_question,h.decision.open_question);
    assert.equal(previous.draft.semantic_value_verified,false);
    assert.equal(previous.draft.truth_verified,false);
    assert.equal(previous.draft.canonical_write,false);
    assert.equal(previous.draft.persistent_write,false);
    assert.equal(previous.draft.model_called,false);
    assert.equal(next.prior.claim,first.prior.claim);
    assert.equal(next.incoming.text,h.sources[1].text);
    assert.equal(h.pilot.isCurrent(next),true);
    assert.equal(JSON.stringify([h.rows,h.notes,h.sources]),before);
    h.rows[1].consent.useForKnowledge=false;
    assert.equal(h.reflection.contextFor(next),null);
    h.rows[1].consent.useForKnowledge=true;
    assert.equal(h.reflection.list().length,0);
    assert.equal(h.pilot.isCurrent(next),true);
  }finally{h.reflection.clear();h.pilot.stop();}
  assert.equal([...h.listeners.values()].reduce((n,s)=>n+s.size,0),0);
});

function addPrior(h,id,text){
  const row={id,sourceId:"insight-"+id,sourceType:"insight",text,status:"approved",local_only:true,consent:{useForKnowledge:true}};
  h.rows.push(row);return row;
}
function addNote(h,id,text){
  h.sources.push({id:"src-"+id,source_app:"aha_notes",source_type:"note",content_type:"text",text,user_created:true,meta:{note_id:"note-"+id}});
  h.notes.push({id:"note-"+id,last_source_event_id:"src-"+id,text});
  const row={id:"corpus-"+id,sourceId:"note-"+id,source:"aha_notes",sourceType:"note",text,status:"approved",local_only:true,consent:{useForKnowledge:true}};
  h.rows.push(row);return row;
}
test("canonical multi-prior follow-up retains the earlier question only for its own approved insight",async()=>{
  const h=fixture();
  const second=addPrior(h,"soil","Vanning av planter kan være gunstig i sandjord.");
  addPrior(h,"excluded","Vanning av planter i tett leirjord gir skader.");
  try{
    assert.equal(h.watch.start({claim_ids:[],corpus_ids:["prior","soil"]}).prior_count,2);
    assert.equal((await h.watch.scan()).active,null);
    const fresh="Faste rammer styrker kreativ utforskning i en øvelse.";
    addNote(h,"first",fresh);
    const first=(await h.watch.scan()).active;
    assert.equal(first.prior.record_id,"prior");
    const saved=h.reflection.save(first,{...h.decision,incoming_quote:fresh});
    h.watch.dismiss();
    addNote(h,"soil","Vanning av planter kan gi skader i tett leirjord.");
    const secondPacket=(await h.watch.scan()).active;
    assert.equal(secondPacket.prior.record_id,"soil");
    assert.equal(h.reflection.contextFor(secondPacket),null);
    h.watch.dismiss();
    addNote(h,"later","Faste rammer styrker kreativ utforskning når deltakerne velger lyd selv.");
    const next=(await h.watch.scan()).active;
    assert.equal(next.prior.record_id,"prior");
    assert.equal(h.reflection.contextFor(next).id,saved);
    assert.equal(h.reflection.contextFor(next).draft.open_question,h.decision.open_question);
    const before=JSON.stringify([h.rows,h.sources,h.notes]);
    assert.equal((await h.watch.scan()).active.prior.record_id,"prior");
    assert.equal(JSON.stringify([h.rows,h.sources,h.notes]),before);
    second.consent.useForKnowledge=false;
    const stopped=await h.watch.scan();
    assert.equal(stopped.outcome,"prior_unavailable");
    assert.equal(stopped.active,null);
    assert.equal(stopped.model_called,false);
    assert.equal(stopped.canonical_write,false);
    assert.equal(stopped.persistent_write,false);
  }finally{h.watch.stop();h.reflection.clear();}
  assert.equal([...h.listeners.values()].reduce((n,s)=>n+s.size,0),0);
});
test("a new source copied verbatim is not repeated across selected prior insights",async()=>{
  const h=fixture();
  addPrior(h,"second","Kreativ utforskning kan svekkes av faste rammer.");
  try{
    h.watch.start({claim_ids:[],corpus_ids:["prior","second"]});
    const text="Faste rammer styrker kreativ utforskning i en øvelse.";
    addNote(h,"one",text);assert.ok((await h.watch.scan()).active);
    h.watch.dismiss();
    addNote(h,"duplicate",text);
    assert.equal((await h.watch.scan()).active,null);
    assert.equal(h.reflection.list().length,0);
  }finally{h.watch.stop();h.reflection.clear();}
});

test("canonical retained lineage preserves both source anchors and invalidates dependent drafts on withdrawal",()=>{
  const h=fixture();
  try{
    const first=h.pilot.inspect("src-0",h.selection).packets[0];
    const parent=h.reflection.save(first,h.decision);
    const second=h.pilot.inspect("src-1",h.selection).packets[0];
    const decision={...h.decision,incoming_quote:h.sources[1].text,
      contribution:"Faste rammer kan gi rom for utforskning når lydvalgene er åpne.",
      changed:"Virkningen kan avhenge av hvilke virkemidler som er frie.",
      open_question:"Hvordan påvirker åpne lydvalg utforskningen?"};
    const child=h.reflection.save(second,decision,{parent_id:parent});
    const chain=h.reflection.history(child);
    assert.equal(chain.length,2);
    assert.equal(chain[0].id,parent);assert.equal(chain[0].parent_id,null);
    assert.equal(chain[1].id,child);assert.equal(chain[1].parent_id,parent);
    assert.equal(chain[0].draft.source_anchor.quote,h.sources[0].text);
    assert.equal(chain[1].draft.source_anchor.quote,h.sources[1].text);
    assert.equal(chain[0].draft.semantic_value_verified,false);
    assert.equal(chain[1].draft.semantic_value_verified,false);
    assert.equal(chain[1].draft.persistent_write,false);
    assert.equal(chain[1].draft.canonical_write,false);
    assert.equal(chain[1].draft.model_called,false);
    assert.equal(h.reflection.contextFor(second).id,parent);
    assert.equal(h.reflection.contextFor(second).question_answered,false);
    h.rows[1].consent.useForKnowledge=false;
    assert.equal(h.reflection.history(child).length,0);
    assert.equal(h.reflection.list().length,0);
    h.rows[1].consent.useForKnowledge=true;
    assert.equal(h.reflection.list().length,0);
  }finally{h.reflection.clear();h.pilot.stop();}
  assert.equal([...h.listeners.values()].reduce((n,s)=>n+s.size,0),0);
});

test("a changed approved premise cannot silently redefine an existing reflection session",async()=>{
  const h=fixture();
  try{
    const prior=h.rows[0],old=prior.text;
    h.watch.start(h.selection);
    const fresh="Faste rammer styrker kreativ utforskning i en øvelse.";
    addNote(h,"scope-first",fresh);
    const first=(await h.watch.scan()).active;
    assert.ok(first);
    const saved=h.reflection.save(first,{...h.decision,incoming_quote:fresh});
    assert.equal(h.reflection.history(saved).length,1);
    prior.text="Faste rammer styrker kreativ utforskning i visse situasjoner.";
    const stopped=await h.watch.scan();
    assert.equal(stopped.outcome,"prior_changed");
    assert.equal(stopped.enabled,false);assert.equal(stopped.active,null);
    assert.equal(h.reflection.history(saved).length,0);
    assert.equal(Object.hasOwn(stopped,"priorSnapshot"),false);
    assert.equal(stopped.canonical_write,false);assert.equal(stopped.persistent_write,false);
    prior.text=old;
    assert.equal(h.reflection.history(saved).length,0);
    assert.equal((await h.watch.scan()).outcome,"disabled");
    h.watch.start(h.selection);
    addNote(h,"scope-new","Faste rammer påvirker kreativ utforskning når lydvalgene er frie.");
    const resumed=await h.watch.scan();
    assert.equal(resumed.active.prior.claim,old);
    assert.equal(resumed.active.incoming.source_event_id,"src-scope-new");
    assert.equal(h.reflection.contextFor(resumed.active),null);
  }finally{h.watch.stop();h.reflection.clear();}
  assert.equal([...h.listeners.values()].reduce((n,s)=>n+s.size,0),0);
});
test("a source-origin change in an inactive selected premise stops the whole multi-prior scope",async()=>{
  const h=fixture();
  const other=addPrior(h,"soil","Vanning av planter kan være gunstig i sandjord.");
  try{
    h.watch.start({claim_ids:[],corpus_ids:["prior","soil"]});
    addNote(h,"scope","Faste rammer styrker kreativ utforskning i en øvelse.");
    assert.equal((await h.watch.scan()).active.prior.record_id,"prior");
    other.sourceId="changed-origin";
    const stopped=await h.watch.scan();
    assert.equal(stopped.outcome,"prior_changed");
    assert.equal(stopped.active,null);assert.equal(stopped.model_called,false);
  }finally{h.watch.stop();h.reflection.clear();}
});

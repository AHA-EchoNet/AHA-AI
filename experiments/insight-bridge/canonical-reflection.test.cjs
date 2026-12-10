"use strict";
// AHA AI cross-repository contract, not a second reflection implementation.
// No model, application storage or actual user records.
const test=require("node:test"),assert=require("node:assert/strict"),vm=require("node:vm"),fs=require("node:fs"),path=require("node:path");
const {verify}=require("./canonical-quality.cjs");
const root=process.env.AHA_CANONICAL_QUALITY_ROOT;
const modules=["ahaInsightRelationClassifierV2","ahaPersonalRetrieval","ahaDialecticalSourceBridge",
  "ahaDialecticalComparison","ahaDialecticalReview","ahaDialecticalLocalPilot","ahaDialecticalReflectionSession"];
function fixture(){
  const base=verify(root),context={console};context.window=context;vm.createContext(context);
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
  return {pilot,reflection,selection,decision,rows,notes,sources,listeners};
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

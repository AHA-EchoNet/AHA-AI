"use strict";
const test=require("node:test"),assert=require("node:assert/strict");
const {demo}=require("./dialectical-chat-demo.cjs");
const {reflect}=require("./dialectical-chat-reflect.cjs");
const root=process.env.AHA_UPSTREAM_ROOT;
if(!root)throw Error("AHA_UPSTREAM_ROOT required");
async function input(){
  const d=await demo(root);
  return {request_id:d.proposal.request_id,outcome:"revise",
    claim:"Kreativ utforskning kan flyttes mellom virkemidler når rammer endres.",
    alternative:"Forskjellen kan også skyldes gruppenes tidligere erfaring.",
    preserved:"Frihet kan åpne for ulike uttrykk.",changed:"Skiller mellom ulike typer handlingsrom.",
    open_question:"Hva skjer dersom gruppenes erfaring er lik?"};
}
test("user reflection creates linked draft without truth or publication claims",async()=>{
  const i=await input(),r=await reflect(root,i),h=r.history.history;
  assert.equal(h.length,2);assert.equal(h[1].parent_id,h[0].revision_id);
  assert.equal(h[1].claim,i.claim);assert.equal(h[1].alternative,i.alternative);
  assert.equal(r.author,"user_draft");assert.equal(r.model_called,false);
  assert.equal(r.trigger_ingest,false);assert.equal(r.canonical_write,false);
  assert.equal(r.persistent_write,false);assert.equal(r.semantic_value_verified,false);
  assert.deepEqual(await reflect(root,i),r);
});
test("retain and unresolved preserve original claim",async()=>{
  const i=await input();
  for(const outcome of ["retain","unresolved"]){
    const r=await reflect(root,{...i,outcome,claim:null});
    assert.equal(r.history.history[1].claim,r.history.history[0].claim);
    assert.equal(r.history.history[1].outcome,outcome);
  }
});
test("reject stale source selection, invented fields, and unsupported withdrawal",async()=>{
  const i=await input();
  await assert.rejects(reflect(root,{...i,request_id:"stale"}),/Stale/);
  await assert.rejects(reflect(root,{...i,quote:"fabricated"}),/Unexpected/);
  await assert.rejects(reflect(root,{...i,outcome:"withdraw",claim:null}),/outcome/);
  await assert.rejects(reflect(root,{...i,outcome:"retain"}),/must not/);
  await assert.rejects(reflect(root,{...i,preserved:" "}),/Invalid reflection/);
});

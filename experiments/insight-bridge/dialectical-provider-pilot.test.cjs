"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const {runPilot}=require("./dialectical-provider-pilot.cjs");
const root=process.env.AHA_UPSTREAM_ROOT;
if(!root)throw Error("AHA_UPSTREAM_ROOT required");
function client(fn){return {responses:{create:fn}};}
function valid(req){
  const p=JSON.parse(req.input[1].content);
  return {status:"completed",output_text:JSON.stringify({
    request_id:p.request_id,relation:"new_condition",
    contribution:"Undersøk om konteksten endrer den tidligere forståelsen.",
    reason:"To ulike observasjoner krever nærmere sammenligning.",
    prior_evidence_index:0,incoming_evidence_index:0,
    open_question:"Hva varierer mellom situasjonene?",
    uncertainty:"Dette er et uverifisert testforslag."
  })};
}
test("pilot defaults to no provider calls",async()=>{
  let calls=0;const c=client(async()=>{calls++;});
  await assert.rejects(runPilot(root,{client:c,model:"test"}),/opt-in/);
  await assert.rejects(runPilot(root,{client:c,model:"test",allowPaidSynthetic:true}),/budget/);
  assert.equal(calls,0);
});
test("bounded provider request uses strict schema, no labels, no storage request",async()=>{
  let calls=0;
  const r=await runPilot(root,{client:client(async req=>{
    calls++;
    assert.equal(req.store,false);assert.equal(req.max_output_tokens,1200);
    assert.equal(req.text.format.strict,true);
    const p=JSON.parse(req.input[1].content);
    assert.deepEqual(Object.keys(p).sort(),["incoming","prior","request_id"]);
    assert.deepEqual(Object.keys(p.prior).sort(),["claim","evidence","source_text"]);
    assert.ok(!req.input[1].content.includes("reference_revision"));
    assert.ok(!req.input[1].content.includes("worth_review"));
    return valid(req);
  }),model:"test-model",allowPaidSynthetic:true,maxCalls:2});
  assert.equal(calls,2);assert.equal(r.provider_calls,2);
  assert.equal(r.rows.filter(r=>r.status==="candidate_for_human_review").length,2);
  assert.equal(r.rows.filter(r=>r.status==="deferred_budget").length,9);
  assert.equal(r.rows.filter(r=>r.status==="not_retrieved").length,1);
  assert.equal(r.truth_verified,false);assert.equal(r.canonical_write,false);
  assert.equal(r.independent_quality_verified,false);
});
test("malformed, incomplete or stale model responses fail closed without retry",async()=>{
  let calls=0;
  const r=await runPilot(root,{client:client(async req=>{
    calls++;
    if(calls===1)return {status:"incomplete"};
    if(calls===2)return {output_text:"not JSON"};
    const v=JSON.parse(valid(req).output_text);v.request_id="stale";
    return {output_parsed:v};
  }),model:"test",allowPaidSynthetic:true,maxCalls:3});
  assert.equal(calls,3);
  assert.equal(r.rows.filter(r=>r.status==="provider_or_validation_failure").length,3);
  assert.equal(r.rows.filter(r=>r.status==="candidate_for_human_review").length,0);
});
test("provider can return a reasoned no-insight decision",async()=>{
  const r=await runPilot(root,{client:client(async req=>{
    const p=JSON.parse(req.input[1].content);
    return {output_parsed:{request_id:p.request_id,relation:"insufficient_evidence",
      contribution:null,reason:"Belegget er utilstrekkelig.",prior_evidence_index:null,
      incoming_evidence_index:null,open_question:null,uncertainty:"Mangler avklarende kilde."}};
  }),model:"test",allowPaidSynthetic:true,maxCalls:1});
  assert.equal(r.rows[0].status,"suppressed_by_supplied_review");
  assert.equal(r.provider_calls,1);
});

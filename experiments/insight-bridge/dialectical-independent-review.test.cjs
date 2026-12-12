"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const {worksheet,score,dimensions}=require("./dialectical-independent-review.cjs");
const corpus=require("./dialectical-quality-cases.json");
function pilot(){
  return {format:"aha-dialectical-provider-pilot-v1",mode:"synthetic",canonical_write:false,persistent_write:false,truth_verified:false,
    rows:corpus.cases.map((c,i)=>i<2?{id:c.id,status:"candidate_for_human_review",result:{
      status:"candidate_for_human_review",contribution:"Testbidrag "+i,open_question:"Hvilken betingelse skiller tilfellene?",
      reason:"Testbegrunnelse",uncertainty:"Uavklart"
    }}:i===2?{id:c.id,status:"suppressed_by_supplied_review",result:{status:"suppressed_by_supplied_review",reason:"Ikke tilstrekkelig",uncertainty:"Uavklart"}}:{id:c.id,status:"deferred_budget"})};
}
function ratings(n){return Object.fromEntries(dimensions.map(d=>[d,n]));}
function judgment(w){
  return {worksheet_id:w.worksheet_id,reviewer_id:"test-reviewer",cases:w.cases.map((c,i)=>{
    const model=c.options.find(o=>o.proposal?.claim==="Testbidrag "+i);
    const r=Object.fromEntries(c.options.map(o=>[o.id,o.proposal?ratings(2):null]));
    if(i===1&&model)r[model.id].source_fidelity=0;
    return {id:c.id,preferred:model?.id||"none",worth_inquiry:i<4,ratings:r,reason:"Synthetic test rating"};
  })};
}
test("worksheet does not include labels or model identity; stable source and options",()=>{
  const p=pilot(),w=worksheet(p);
  assert.deepEqual(worksheet(p),w);
  assert.equal(w.cases.length,12);
  assert.equal(w.cases[0].options.length,3);
  assert.equal(w.cases[0].options.some(o=>o.proposal?.claim==="Testbidrag 0"),true);
  for(const c of w.cases){
    assert.equal("worth_review" in c,false);
    assert.equal("reference_revision" in c,false);
    assert.equal("weak_revision" in c,false);
  }
});
test("fidelity failure cannot be hidden by other strong ratings",()=>{
  const p=pilot(),w=worksheet(p),r=score(p,judgment(w));
  assert.equal(r.reviewable,3);assert.equal(r.shown,2);
  assert.equal(r.coverage,0.25);
  assert.equal(r.quality_pass_rate,0.5);
  assert.equal(r.incorrect_suppression,1);
  assert.equal(r.useful_cases_missed_before_review,1);
  assert.equal(r.cases[0].quality_pass,true);
  assert.equal(r.cases[1].quality_pass,false);
  assert.equal(r.independent_quality_verified,false);
  assert.equal(r.canonical_write,false);
});
test("invalid, stale, incomplete and duplicate judgments fail closed",()=>{
  const p=pilot(),w=worksheet(p),j=judgment(w);
  assert.throws(()=>score(p,{...j,worksheet_id:"wrong"}),/stale/);
  assert.throws(()=>score(p,{...j,cases:j.cases.slice(0,-1)}),/stale/);
  const dup=structuredClone(j);dup.cases[1]=dup.cases[0];
  assert.throws(()=>score(p,dup),/case judgment/);
  const invalid=structuredClone(j),key=Object.keys(invalid.cases[0].ratings).find(k=>invalid.cases[0].ratings[k]);
  invalid.cases[0].ratings[key].novelty=3;
  assert.throws(()=>score(p,invalid),/Ratings/);
});
test("no-model-run does not receive a quality score",()=>{
  const p=pilot();p.rows=p.rows.map(r=>({id:r.id,status:"deferred_budget"}));
  const w=worksheet(p),r=score(p,judgment(w));
  assert.equal(r.reviewable,0);assert.equal(r.quality_pass_rate,null);assert.equal(r.preferred_model_rate,null);
});

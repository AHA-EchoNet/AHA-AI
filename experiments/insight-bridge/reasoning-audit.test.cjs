"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const {audit}=require("./reasoning-audit.cjs");
const {reason}=require("./conditional-reasoning.cjs");
const {reasoningFixture,lit}=require("./reasoning-fixture.cjs");
const root=process.env.AHA_UPSTREAM_ROOT;
if(!root)throw Error("AHA_UPSTREAM_ROOT required");
test("independent replay accepts conditional and blocked traces without claiming truth",()=>{
  for(const change of [
    x=>{},x=>x.premises.pop(),x=>x.premises[0].literal.positive=false,
    x=>x.premises.push({literal:lit("shared-metrics",false),evidence_index:2}),
    x=>x.target.positive=false,x=>x.target=lit("unknown"),
    x=>x.target=lit("shared-metrics")
  ]){
    const x=reasoningFixture();change(x);
    const r=reason(root,x),before=JSON.stringify(r),a=audit(root,x,r);
    assert.equal(a.status,"structurally_consistent",JSON.stringify(a));
    assert.equal(a.truth_verified,false);
    assert.equal(a.semantic_review_required,true);
    assert.equal(JSON.stringify(r),before);
  }
});
test("reject altered quotes, evidence hashes and offsets",()=>{
  for(const change of [
    r=>r.trace[0].evidence[0].evidence.quote="Fabricated",
    r=>r.trace[0].evidence[0].evidence.source_sha256="0".repeat(64),
    r=>r.trace[0].evidence[0].evidence.start_utf16++
  ]){const x=reasoningFixture(),r=reason(root,x);change(r);assert.equal(audit(root,x,r).status,"rejected");}
});
test("reject fabricated conclusions or modified rules",()=>{
  for(const change of [
    r=>r.trace.at(-1).positive=false,
    r=>r.trace.at(-1).assumption="Altered assumption",
    r=>r.trace.at(-1).dependencies[0].status="opposite",
    r=>r.status="source_bound_assignment"
  ]){const x=reasoningFixture(),r=reason(root,x);change(r);assert.equal(audit(root,x,r).status,"rejected");}
});
test("reject missing, reordered, duplicate or unrelated steps",()=>{
  for(const change of [
    r=>r.trace.shift(),
    r=>r.trace.reverse(),
    r=>r.trace.splice(1,0,structuredClone(r.trace[0])),
    r=>r.trace.unshift({atom:"unrelated",status:"missing_premise",positive:null})
  ]){const x=reasoningFixture(),r=reason(root,x);change(r);assert.equal(audit(root,x,r).status,"rejected");}
});
test("reject overclaimed authority and source identity mismatch",()=>{
  for(const change of [
    r=>r.truth=true,r=>r.conclusion_verified=true,r=>r.canonical_write=true,
    r=>r.review_required=false,r=>r.worksheet_sha256="0".repeat(64),
    r=>r.trace.at(-1).assumption_verified=true,r=>r.warning="Proven fact"
  ]){const x=reasoningFixture(),r=reason(root,x);change(r);assert.equal(audit(root,x,r).status,"rejected");}
});
test("reject a claimed derivation when a required premise is absent",()=>{
  const x=reasoningFixture(),r=reason(root,x);x.premises.pop();
  assert.equal(audit(root,x,r).status,"rejected");
});
test("reject cyclic rules even outside the target",()=>{
  const x=reasoningFixture(),r=reason(root,x);
  x.rules.push({id:"cycle",if:[lit("unused")],then:lit("unused"),assumption:"Test"});
  assert.equal(audit(root,x,r).status,"rejected");
});

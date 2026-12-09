"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const {reason}=require("./conditional-reasoning.cjs");
const {reasoningFixture,lit}=require("./reasoning-fixture.cjs");
const root=process.env.AHA_UPSTREAM_ROOT;
if(!root)throw Error("AHA_UPSTREAM_ROOT required");
test("two-step derivation retains evidence and assumptions without truth claim",()=>{
  const x=reasoningFixture(),before=JSON.stringify(x),r=reason(root,x);
  assert.equal(JSON.stringify(x),before);
  assert.equal(r.status,"conditional_derivation");
  assert.equal(r.trace.filter(s=>s.status==="conditional_derivation").length,2);
  assert.equal(r.trace.filter(s=>s.status==="source_bound_assignment").length,2);
  assert.equal(r.trace.at(-1).atom,x.target.atom);
  assert.equal(r.truth,null);assert.equal(r.conclusion_verified,false);
  assert.equal(r.canonical_write,false);assert.equal(r.model_called,false);
  for(const s of r.trace.filter(s=>s.rule_id))assert.equal(s.assumption_verified,false);
});
test("missing premise propagates to target",()=>{
  const x=reasoningFixture();x.premises.pop();
  const r=reason(root,x);
  assert.equal(r.status,"blocked_premise");
  assert.equal(r.trace.find(s=>s.atom==="local-explanations").status,"missing_premise");
  assert.equal(r.trace.at(-1).positive,null);
});
test("opposite premise cannot satisfy rule",()=>{
  const x=reasoningFixture();x.premises[0].literal.positive=false;
  const r=reason(root,x);
  assert.equal(r.status,"blocked_premise");
  assert.ok(r.trace.find(s=>s.rule_id==="combine").dependencies.some(d=>d.status==="opposite"));
});
test("conflicting supplied interpretations block downstream derivation",()=>{
  const x=reasoningFixture();
  x.premises.push({literal:lit("shared-metrics",false),evidence_index:2});
  const r=reason(root,x);
  assert.equal(r.status,"blocked_conflict");
  assert.equal(r.trace.find(s=>s.atom==="shared-metrics").status,"conflicting_premises");
});
test("cycles and ambiguous conclusions fail closed",()=>{
  for(const change of [
    x=>x.rules[0].if=[lit("comparison-candidate")],
    x=>x.rules[1].then=lit("flexible-standard"),
    x=>x.rules[1].then=lit("shared-metrics"),
    x=>x.rules.push({id:"unused-cycle",if:[lit("unused")],then:lit("unused"),assumption:"Test"})
  ]){const x=reasoningFixture();change(x);assert.throws(()=>reason(root,x));}
});
test("reject unknown evidence and injected verification",()=>{
  for(const change of [
    x=>x.premises[0].evidence_index=999,
    x=>x.premises[1].evidence_index=0,
    x=>x.rules[0].verified=true,
    x=>x.hypothesis_id="unknown",
    x=>x.rules[0].assumption=""
  ]){const x=reasoningFixture();change(x);assert.throws(()=>reason(root,x));}
});
test("opposite target is not derived as requested",()=>{
  const x=reasoningFixture();x.target.positive=false;
  assert.equal(reason(root,x).status,"opposite_literal");
});

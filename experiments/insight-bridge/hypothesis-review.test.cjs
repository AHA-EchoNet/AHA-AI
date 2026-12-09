"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const {prepare}=require("./hypothesis-review.cjs");
const {hypothesisFixture}=require("./hypothesis-fixture.cjs");
const root=process.env.AHA_UPSTREAM_ROOT;
if(!root)throw Error("AHA_UPSTREAM_ROOT required");
test("two competing hypotheses, exact evidence, no truth judgment",()=>{
  const input=hypothesisFixture(),before=JSON.stringify(input);
  const r=prepare(root,input);
  assert.equal(JSON.stringify(input),before);
  assert.equal(r.hypotheses.length,2);
  assert.equal(r.review_dimensions.length,5);
  assert.equal(r.canonical_write,false);
  assert.equal(r.model_called,false);
  assert.equal(r.review_required,true);
  assert.match(r.worksheet_sha256,/^[a-f0-9]{64}$/);
  assert.equal(prepare(root,input).worksheet_sha256,r.worksheet_sha256);
  for(const h of r.hypotheses){
    assert.equal(h.truth,null);assert.equal(h.assessment,null);
    for(const e of h.evidence){
      const source=input.cross_domain.fixture.sources.find(s=>s.id===e.source_id);
      assert.equal(source.source_text.slice(e.start_utf16,e.end_utf16),e.quote);
      assert.equal(e.role_verified,false);
    }
  }
});
test("requires competing explanations and distinct falsifier",()=>{
  for(const change of [
    x=>x.hypotheses.pop(),
    x=>x.hypotheses[1].claim=x.hypotheses[0].claim,
    x=>x.hypotheses[0].falsifier=x.hypotheses[0].prediction
  ]){const x=hypothesisFixture();change(x);assert.throws(()=>prepare(root,x));}
});
test("must include support and limitation or counterexample",()=>{
  const x=hypothesisFixture();
  x.hypotheses[0].evidence=x.hypotheses[0].evidence.filter(e=>e.role==="supports");
  assert.throws(()=>prepare(root,x),/limitation/);
});
test("reject fabricated evidence and unknown source",()=>{
  for(const change of [
    x=>x.hypotheses[0].evidence[0].quote="Oppdiktet belegg.",
    x=>x.hypotheses[0].evidence[0].source_id="demo-other",
    x=>x.hypotheses[0].evidence[0].role="proven"
  ]){const x=hypothesisFixture();change(x);assert.throws(()=>prepare(root,x));}
});
test("cannot select rejected or nonexistent insight pair",()=>{
  const x=hypothesisFixture();x.pair[1]="demo-school:99";
  assert.throws(()=>prepare(root,x),/eligible/);
});
test("no injected authority or private metadata",()=>{
  for(const change of [
    x=>x.canonical_write=true,
    x=>x.hypotheses[0].accepted=true,
    x=>x.hypotheses[0].memory="private",
    x=>x.hypotheses[0].evidence[0].role_verified=true
  ]){const x=hypothesisFixture();change(x);assert.throws(()=>prepare(root,x));}
});

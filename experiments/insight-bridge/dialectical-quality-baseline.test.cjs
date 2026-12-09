"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const corpus=require("./dialectical-quality-cases.json");
const {measure,reviewPackets}=require("./dialectical-quality-baseline.cjs");
const root=process.env.AHA_UPSTREAM_ROOT;
if(!root)throw Error("AHA_UPSTREAM_ROOT required");
test("balanced author-labelled corpus covers six domains and distinct failure modes",()=>{
  assert.equal(corpus.cases.length,12);
  assert.equal(new Set(corpus.cases.map(c=>c.id)).size,12);
  assert.equal(new Set(corpus.cases.map(c=>c.domain)).size,6);
  assert.equal(corpus.cases.filter(c=>c.worth_review).length,6);
  assert.equal(corpus.cases.filter(c=>!c.worth_review).length,6);
  for(const c of corpus.cases){
    assert.equal(typeof c.weak_revision,"string");
    assert.equal(c.reference_revision!==null,c.worth_review);
    assert.notEqual(c.reference_revision,c.weak_revision);
  }
});
test("measure actual upstream retrieval and report misses rather than assuming quality",()=>{
  const r=measure(root);
  assert.equal(r.total,12);
  assert.equal(Object.values(r.counts).reduce((a,b)=>a+b,0),12);
  assert.equal(r.counts.TP+r.counts.FN,6);
  assert.equal(r.counts.TN+r.counts.FP,6);
  assert.equal(r.intellectual_quality_measured,false);
  assert.equal(r.model_called,false);
  assert.equal(r.canonical_write,false);
  assert.deepEqual(measure(root),r);
  console.log("DIALECTICAL_BASELINE "+JSON.stringify(r));
});
test("review packets withhold expected labels and expose source context",()=>{
  const packets=reviewPackets();
  assert.equal(packets.length,12);
  for(const p of packets){
    assert.equal(p.choices.length,2);
    assert.equal(p.dimensions.length,5);
    assert.equal(p.review_required,true);
    assert.equal("worth_review" in p,false);
    assert.equal("reference_revision" in p,false);
    assert.equal("weak_revision" in p,false);
    assert.ok(p.prior.sentences.length&&p.incoming.sentences.length);
  }
  assert.deepEqual(reviewPackets(),packets);
});

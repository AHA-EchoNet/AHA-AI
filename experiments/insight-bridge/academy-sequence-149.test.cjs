"use strict";
const test=require("node:test"),assert=require("node:assert/strict");
const {train,assess}=require("./academy-sequence-149.cjs");
const model=require("./academy-sequence-149.json");
const {triples}=require("./academy-order-149.cjs");
const sample=["Bakeriet står ved elva.","Bakeriet ble grunnlagt i 1900.","I dag er det et bibliotek som åpnet i 1990."];
test("149 reject incomplete and oversized inputs",()=>{
  for(const xs of [[],sample.slice(0,2),[...sample,"Ny."],["x","y","z"],["a.".repeat(600),"b.","c."]])
    assert.throws(()=>assess(xs));
});
test("149 preserve first sentence and never mutate the input",()=>{
  const input=Object.freeze(sample.slice());
  const out=assess(input);
  assert.equal(out.proposal[0],input[0]);
  assert.deepEqual([...out.proposal].sort(),[...input].sort());
});
test("149 ties and missing calibration cannot trigger reordering",()=>{
  const same=[sample[0],sample[1],sample[1]];
  for(const t of [same,sample]){
    const r=assess(t,t===same?model:{...model,threshold:null});
    assert.equal(r.action,"abstain");assert.deepEqual(r.proposal,t);
  }
});
test("149 reversal negates margin and preserves the decision",()=>{
  const [a,b,c]=sample;
  const left=assess(sample),right=assess([a,c,b]);
  assert.ok(Math.abs(left.margin+right.margin)<1e-8);
  assert.ok(left.action!=="abstain");
  assert.deepEqual(left.proposal,right.proposal);
});
test("149 fit and calibrate without holdout data",{skip:!process.env.AHA_ROOT||!process.env.HISTORY_GO_ROOT},()=>{
  const docs=require("./academy-data-148.cjs").load().train;
  assert.deepEqual(train(docs),model);
  assert.equal(model.validation.total,triples(docs).length);
});
test("149 extended audit and order symmetry",{skip:process.env.AUDIT_149!=="1"},()=>{
  const {evaluate}=require("./academy-sequence-eval-149.cjs");
  assert.deepEqual(evaluate(),require("./academy-sequence-metrics-149.json"));
  for(const [a,b,c] of triples(require("./academy-holdout-149.cjs").collect().docs)){
    const x=assess([a,b,c]),y=assess([a,c,b]);
    assert.ok(Math.abs(x.margin+y.margin)<1e-8);
    if(x.action==="abstain"){
      assert.equal(y.action,"abstain");
      assert.deepEqual(y.proposal,[a,c,b]);
    } else assert.deepEqual(x.proposal,y.proposal);
  }
});

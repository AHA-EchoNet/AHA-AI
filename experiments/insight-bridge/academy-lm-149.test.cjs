"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const lm=require("./academy-lm-149.cjs");
const ctx=require("./academy-context-149.cjs");
const order=require("./academy-order-149.cjs");
const {propose}=require("./academy-paragraph-149.cjs");
const {trainingPairs}=require("./academy-training-149.cjs");
const {benchmarks,evaluate,report}=require("./academy-eval-149.cjs");
const metrics=require("./academy-metrics-149.json");
const external=!!(process.env.HISTORY_GO_ROOT && process.env.AHA_ROOT);

test("149 reproduce syntax weights without external data",()=>{
  assert.deepEqual(lm.fit(trainingPairs()),require("./academy-149.json"));
  assert.equal(new Set(trainingPairs().flat()).size,528);
});
test("149 benchmark contains 64 separate, unseen pairs of permutations",()=>{
  const known=new Set(trainingPairs().flat()),rows=Object.values(benchmarks()).flat();
  assert.equal(new Set(rows.flat()).size,128);
  for(const [a,b] of rows){
    assert.ok(!known.has(a) && !known.has(b));
    assert.deepEqual(a.match(/[a-zæøå]+/g).sort(),b.match(/[a-zæøå]+/g).sort());
    assert.equal(lm.compare(a,b).order,-lm.compare(b,a).order);
  }
});
test("149 compare rejects substitutions, missing words and unknown checkpoints",()=>{
  assert.throws(()=>lm.compare("De sover.","De leser."));
  assert.throws(()=>lm.compare("Vi venter.","Vi venter ikke."));
  assert.throws(()=>lm.compare("",""));
  assert.throws(()=>lm.compare("x","x",{}));
});
test("149 earlier grammar baseline and the new benchmark remain reproducible",()=>{
  const {natural,...frozen}=metrics.syntax;
  assert.deepEqual(evaluate(false),frozen);
  assert.equal(frozen.original.base,require("./academy-metrics-148.json").diagnostics.current.grammar.hits);
});
test("149 paragraph keeps all three sentences and spacing, second pass is stable",()=>{
  const input="I dag de kommer hjem.  De ikke har reist.\nVi drar fordi toget er ikke fullt.";
  const result="I dag kommer de hjem.  De har ikke reist.\nVi drar fordi toget ikke er fullt.";
  assert.equal(lm.revise(input),result);
  assert.equal(lm.revise(result),result);
});
test("149 avoid ambiguous prepositions, fragments, questions and multiple edits",()=>{
  for(const t of ["Boka om byen er ikke ny.","Etter en uke ble det kaldt.","I den byen bor vi.",
    "Fordi skolen ikke er åpen.","Har ikke hun reist?","Nå!","Vi har ikke reist, sa hun.",
    "Han ikke har reist og hun ikke har lest.","","Det gamle huset er ikke solgt."])
    assert.equal(lm.revise(t),t);
});
test("149 identical context remains undecided, reversing choices reverses preference",()=>{
  const a="Her bor det tre familier.",b="Langs elva ligger fabrikken.",c="Fabrikken ble stengt.";
  assert.equal(ctx.compareHistory(a,a,c).choice,0);
  assert.equal(ctx.compareHistory(a,b,c).choice,-ctx.compareHistory(b,a,c).choice);
  assert.equal(ctx.compareHistory(a,b,c).choice,-1);
});
test("149 compare all paragraph permutations, preserve input order on ties and duplicates",()=>{
  const sentences=["A.","B.","C.","D."];
  const best=propose(sentences,(a,b)=>["A.D.","D.C.","C.B."].includes(a+b)?1:0);
  assert.deepEqual(best.order,[0,3,2,1]);
  assert.deepEqual(sentences,["A.","B.","C.","D."]);
  assert.deepEqual(propose(["A.","A.","C."],()=>0).order,[0,1,2]);
  assert.throws(()=>propose(["A."]));
  assert.throws(()=>propose(["A.","B"]));
  assert.throws(()=>propose(Array(9).fill("A.")));
});
test("149 no phrase generation or missing sentences in an order proposal",()=>{
  const xs=["Først åpnet butikken.","I dag er den stengt.","Senere ble den utvidet."];
  const result=propose(xs);
  assert.equal(result.order[0],0);
  assert.deepEqual([...result.proposal].sort(),[...xs].sort());
  assert.ok(result.gain>=0);
});
test("149 train both context models using only the 148 training split",{skip:!external},()=>{
  const {train}=require("./academy-data-148.cjs").load();
  assert.deepEqual(ctx.fitContext(train),require("./academy-context-149.json"));
  assert.deepEqual(order.fitOrder(train),require("./academy-order-149.json"));
});
test("149 reproduce natural-language tests including sequence scoring",{skip:!external},()=>{
  const {train,...sets}=require("./academy-data-148.cjs").load();
  assert.deepEqual(report(),metrics);
  const independent=order.orderBenchmark(Object.values(sets).flat());
  assert.equal(independent.ranked,metrics.paragraphs.ranked);
  assert.equal(independent.n,metrics.paragraphs.n);
});

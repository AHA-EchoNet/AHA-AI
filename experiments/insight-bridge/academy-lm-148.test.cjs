"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const lm=require("./academy-lm-148.cjs");
const {places,normalize,chapters,alphabet}=require("./academy-data-148.cjs");
const saved=require("./academy-148.json");
const metrics=require("./academy-metrics-148.json");
const model=lm.unpack(saved);

test("148 unique source paths, blob IDs and unchanged old split",()=>{
  assert.equal(places.length,1201);
  assert.equal(new Set(places.map(x=>x.path)).size,places.length);
  assert.equal(new Set(places.map(x=>x.sha)).size,places.length);
  assert.equal(places.slice(0,340).filter(x=>x.test).length,38);
  assert.equal(places.filter(x=>x.test).length,125);
  for (const [i,x] of places.slice(340).entries()) assert.equal(x.test,i%10===0);
});
test("148 extract introductory prose only",()=>{
  const text="Dette er en undervisningstekst som står først i et kapittel.";
  assert.deepEqual(chapters("# Tittel\n## 1. Eksempel\n\n"+text+"\nØvelse: Skriv.\n## Sluttoppgave\nIkke ta med."),[text]);
  assert.throws(()=>chapters("## 1. Kapittel\nØvelse: Fyll ut."));
});
test("148 subwords are learned within words and from visible characters only",()=>{
  const pairs=lm.learn(["hus hus hus hus"],2);
  assert.deepEqual(pairs,["h u","hu s"]);
  const unit=lm.feature(pairs);
  assert.equal(unit("et hu"),0);
  assert.equal(unit("et hus"),1);
  assert.equal(unit("hu s"),-1);
  assert.equal(unit("hus "),-1);
  assert.equal(lm.feature(["a a"])("aaa"),-1);
});
test("148 checkpoint binds BPE, neural weights and counts",()=>{
  assert.equal(saved.pairs.length,512);
  assert.equal(model.w.length,79880);
  assert.equal(model.table.size,167521);
  for (const field of ["pairs","weights","counts"]) {
    assert.throws(()=>lm.unpack({...saved,[field]:saved[field].slice(1)}),/mismatch/);
  }
});
test("148 count table stores only repeated suffixes with valid character indices",()=>{
  for (const [ctx,row] of model.table) {
    assert.ok(ctx.length>0 && ctx.length<=9 && row.length%2===0);
    let total=0;
    for (let i=0;i<row.length;i+=2) {
      assert.ok(row[i]>=0 && row[i]<alphabet.length && row[i+1]>0);
      total+=row[i+1];
    }
    assert.ok(total>=2);
  }
});
test("148 probability mass, context boundary and active subword embeddings",()=>{
  for (const ctx of ["","oslo","æøå","huset ","."]) {
    const p=lm.predict(model,ctx);
    assert.ok(p.every(x=>x>0 && x<=1));
    assert.ok(Math.abs(p.reduce((a,b)=>a+b)-1)<1e-10);
  }
  const suffix="a".repeat(31);
  assert.notDeepEqual(lm.predict(model,"b"+suffix,true),lm.predict(model,"c"+suffix,true));
  assert.deepEqual(lm.predict(model,"ab"+suffix),lm.predict(model,"cb"+suffix));
  assert.notDeepEqual(lm.predict(model,"er",true),lm.predict({...model,unit:()=>-1},"er",true));
});
test("148 deterministic generation with short and Unicode prompts",()=>{
  assert.equal(normalize("A\u030A"),"å");
  for (const prompt of ["","Oslo","A\u030A","🗺"]) {
    const run=()=>lm.generate(model,prompt,64,lm.random(148));
    assert.equal(run().length,64);
    assert.equal(run(),run());
  }
});
test("148 aligned targets and frozen 147 reference on the first 38 places",()=>{
  const previous=require("./academy-147.json").metrics;
  for (const split of ["original","extra"]) assert.deepEqual(metrics.scores[split].previous,previous[split].current);
  for (const {previous,network,current} of Object.values(metrics.scores)) {
    assert.equal(network.n,previous.n);
    assert.equal(current.n,previous.n);
    assert.ok(current.bits<previous.bits);
  }
});
const external=Boolean(process.env.HISTORY_GO_ROOT && process.env.AHA_ROOT);
test("148 independently recompute the frozen benchmark on pinned sources",{skip:!external},()=>{
  const {evaluate}=require("./academy-eval-148.cjs");
  assert.deepEqual(evaluate(model),metrics);
});
test("148 retrain from the pinned training split",{skip:!external || process.env.RETRAIN_148!=="1"},()=>{
  const {train}=require("./academy-data-148.cjs").load();
  const rebuilt=lm.train(train);
  assert.equal(rebuilt.weights===saved.weights,true);
  assert.deepEqual(rebuilt.pairs,saved.pairs);
  assert.deepEqual(lm.unpack(rebuilt).table,model.table);
});

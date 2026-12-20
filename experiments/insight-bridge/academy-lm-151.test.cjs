"use strict";
const test=require("node:test"),assert=require("node:assert/strict");
const old=require("./academy-lm-150.cjs"),lm=require("./academy-lm-151.cjs");
const {predict,prepare,prompts,evaluate}=require("./academy-eval-151.cjs");
const m=lm.open();
test("151 validated model and counts",()=>{
  assert.equal(m.vocab.length-3,11692);assert.equal(m.documents,2394);
  assert.throws(()=>lm.open({version:150}));
  assert.throws(()=>lm.open({...require("./academy-151.json"),filter:""}));
});
test("151 sparse top word equals full distribution",()=>{
  const o=prepare(m);
  for(const w of old.words("stedet er et eksempel på hvordan byen ble til og senere ble brukt")){
    const p=old.distribution(m,o.h);
    assert.equal(predict(o),m.vocab[p.indexOf(Math.max(...p.slice(3)))]);
    o.h.push(m.ids.get(w)??1);
  }
});
test("151 no invention on unknown terminal word or invalid length",()=>{
  for(const s of ["","a ".repeat(9),"huset ukjentabcxyz"])assert.ok(lm.generate(m,s).reason);
});
test("151 deterministic, respects input and never appends a flagged window",()=>{
  for(const [i,start]of prompts.entries()){
    const a=lm.generate(m,start,i+150);
    assert.deepEqual(a,lm.generate(m,start,i+150));
    assert.ok(a.text.toLowerCase().startsWith(start+" "));
    const ids=old.words(a.text).map(w=>m.ids.get(w)??1);
    assert.ok(ids.length>=6 && ids.length<=20);
    for(let j=6;j<=ids.length;j++)assert.ok(!lm.seen(m.filter,ids.slice(j-6,j)));
  }
});
test("151 filter covers both ends without crossing sentence boundaries",()=>{
  const ids=new Map("a b c d e f g".split(" ").map((w,i)=>[w,i+3]));
  const f=lm.buildFilter(["a b c d e f g. a b c d e f."],ids);
  assert.ok(lm.seen(f,[3,4,5,6,7,8]));
  assert.ok(lm.seen(f,[4,5,6,7,8,9]));
  assert.ok(!lm.seen(f,[5,6,7,8,9,3]));
});
test("151 rebuild model from pinned training sources",{skip:!process.env.AHA_ROOT||!process.env.HISTORY_GO_ROOT||process.env.AUDIT_151!=="1"},()=>{
  const fresh=lm.open(lm.fit());
  assert.deepEqual(fresh,m);
});
test("151 regenerate scores and compare both systems",{skip:process.env.AUDIT_151!=="1"},()=>{
  assert.deepEqual(evaluate(),require("./academy-metrics-151.json"));
});

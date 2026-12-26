"use strict";
const test=require("node:test"),assert=require("node:assert/strict");
const {category,evaluate,run}=require("./academy-diagnostics-161.cjs");
const {alphabet}=require("./academy-data-148.cjs");
const uniform=()=>Array(alphabet.length).fill(1/alphabet.length);
test("character categories form disjoint partition",()=>{
  assert.equal(category("å",undefined),"word_start");
  assert.equal(category("ø","a"),"word_internal");
  assert.equal(category(" ","a"),"space");
  assert.equal(category("2","a"),"digit");
  assert.equal(category(".","2"),"punctuation");
});
test("all denominator includes every character and empty subgroup is explicit",()=>{
  const r=evaluate(["åa 2."],{model:uniform}).model;
  assert.equal(r.all.n,5);
  assert.equal(Object.entries(r).filter(([k])=>k!=="all").reduce((n,[,v])=>n+v.n,0),5);
  const other=evaluate(["a"],{model:uniform}).model;
  assert.equal(other.digit.accuracy,null);
  assert.equal(other.all.bits,Number(Math.log2(alphabet.length).toFixed(6)));
});
test("known predictor scores top one, top three and calibration",()=>{
  const p=Array(alphabet.length).fill(0);p[alphabet.indexOf("a")]=.7;p[alphabet.indexOf("b")]=.2;p[alphabet.indexOf("c")]=.1;
  const r=evaluate(["abc"],{model:()=>p}).model.all;
  assert.equal(r.accuracy,.333333);assert.equal(r.top3,1);assert.equal(r.ece,.366667);
});
test("context is bounded and does not include unseen target",()=>{
  const seen=[];evaluate(["a".repeat(33)+"b"],{model:ctx=>{seen.push(ctx);return uniform()}});
  assert.equal(seen[0],"");assert.equal(seen.at(-1),"a".repeat(32));
});
test("invalid test and probabilities rejected",()=>{
  assert.throws(()=>evaluate(["A"],{model:uniform}));
  assert.throws(()=>evaluate(["a"],{model:()=>[1]}));
});
test("frozen digest guard checks real input before scoring",()=>{
  const fs=require("node:fs"),os=require("node:os"),path=require("node:path");
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),"aha161-"));
  try{const file=path.join(dir,"fake.json");fs.writeFileSync(file,JSON.stringify({test:["abc"]}));assert.throws(()=>run(file),/Wrong frozen test set/);}
  finally{fs.rmSync(dir,{recursive:true,force:true})}
});
test("published aggregate matches historical 160 comparison and every partition",()=>{
  const {metrics,testDigest}=require("./academy-diagnostics-161.json");
  const old=require("./academy-compare-160.json"),m160=require("./academy-metrics-160.json");
  assert.equal(testDigest,old.testDigest);
  for(const [key,expected] of [["v148hybrid",old.v148],["v148neural",old.v148neural],["v160",m160.test]]){
    const rows=metrics[key],n=rows.all.n;
    assert.equal(n,71166);
    assert.equal(rows.all.accuracy,expected.accuracy);
    assert.equal(rows.all.bits,expected.bits);
    const parts=Object.entries(rows).filter(([id])=>id!=="all").map(([,v])=>v);
    assert.equal(parts.reduce((s,v)=>s+v.n,0),n);
    assert.ok(Math.abs(parts.reduce((s,v)=>s+v.bits*v.n,0)/n-rows.all.bits)<1e-6);
    assert.ok(Math.abs(parts.reduce((s,v)=>s+v.accuracy*v.n,0)/n-rows.all.accuracy)<1e-6);
  }
});

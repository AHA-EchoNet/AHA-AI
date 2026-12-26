"use strict";
const test=require("node:test"),assert=require("node:assert/strict");
const lm=require("./academy-lm-150.cjs"),saved=require("./academy-150.json"),m=lm.unpack(saved);
test("150 exclude singletons, preserve boundaries",()=>{
  const sample=lm.fit(["huset står. elva renner.","huset står. elva renner. spor"]);
  assert.ok(!sample.vocab.includes("spor"));
  const a=lm.unpack(sample);
  assert.equal(a.rows.get(String(a.ids.get("står"))).counts.has(a.ids.get("elva")),false);
});
test("150 sparse counts and token IDs",()=>{
  assert.equal(m.vocab.length-3,2890);
  for(const [key,row] of m.rows){
    assert.ok(key.split(".").length<=4);
    assert.ok(key.split(".").every(id=>m.vocab[id]));
    for(const count of row.counts.values())assert.ok(count>=2);
  }
});
test("150 normalized probabilities and four-word horizon",()=>{
  const h=[2,4,8,18,15];
  const p=lm.distribution(m,h);
  assert.ok(Math.abs(p.reduce((x,y)=>x+y)-1)<1e-10);
  assert.deepEqual(p,lm.distribution(m,h.slice(-4)));
  assert.ok(p.every(x=>x>=0));
});
test("150 reproducible free generation and length cap",()=>{
  for(const start of ["","byen","på torget","ukjentord"]){
    const a=lm.free(m,start,150);
    assert.deepEqual(a,lm.free(m,start,150));
    assert.ok(lm.words(a.text).length<=24 && a.text.endsWith("."));
    assert.ok(!a.text.includes("<"));
  }
  assert.throws(()=>lm.free(m,"x ".repeat(11),0));
});
test("150 controlled sketches contain a recurring subject and known words",()=>{
  assert.throws(()=>lm.guided(m,"constructor",150));
  for(const [topic,[places]] of Object.entries(lm.topics)){
    const rows=lm.guided(m,topic,150);
    assert.equal(rows.length,3);
    assert.ok(places.some(w=>lm.words(rows[0]).includes(w)&&lm.words(rows[2]).includes(w)));
    assert.ok(rows.flatMap(lm.words).every(w=>m.ids.has(w)));
  }
});
test("150 source-only rebuild",{skip:!process.env.AHA_ROOT||!process.env.HISTORY_GO_ROOT},()=>{
  assert.deepEqual(lm.fit(require("./academy-data-148.cjs").load().train),saved);
});
test("150 reproduce all scores",{skip:process.env.AUDIT_149!=="1"},()=>{
  assert.deepEqual(require("./academy-eval-150.cjs").evaluate(m),require("./academy-metrics-150.json"));
});

"use strict";
const test=require("node:test"),assert=require("node:assert/strict");
const lm=require("./academy-lm-146.cjs"),saved=require("./academy-146.json");
const local=process.env.HISTORY_GO_ROOT?test:test.skip;
test("146 frozen inference without source checkout",()=>{
  assert.equal(saved.model.flat().length,4320);
  assert.ok(saved.model.flat().every(Number.isFinite));
  assert.equal(lm.generate(saved.model,"Oslo",80,()=>.5).length,80);
  assert.ok(saved.after.bits<saved.early.bits);
});
const corpus=require("./academy-corpus-146.json");
local("146 disjoint documents",()=>{
  assert.equal(new Set(corpus.map(x=>x.path)).size,40);
  assert.equal(lm.test.length,8);
  assert.equal(lm.train.length,35);
  for(const s of lm.test)assert.ok(!lm.train.some(t=>t.join()===s.join()));
});
local("146 checkpoint and retraining",()=>{
  assert.deepEqual(lm.score(saved.model),saved.after);
  assert.deepEqual(lm.fit().after,saved.after);
  assert.equal(lm.generate(saved.model,"Oslo",80,()=>.5).length,80);
});
local("146 compare with additive-smoothed bigram",()=>{
  const counts=Array.from({length:45},()=>Array(45).fill(.5));
  for(const s of lm.train)for(let i=1;i<s.length;i++)counts[s[i-1]][s[i]]++;
  let loss=0,n=0;
  for(const s of lm.test)for(let i=5;i<s.length;i++){
    const row=counts[s[i-1]];
    loss-=Math.log2(row[s[i]]/row.reduce((a,b)=>a+b));n++;
  }
  assert.equal(n,saved.after.n);
  console.log("Bigram bits",loss/n);
  assert.ok(loss/n>saved.after.bits);
});

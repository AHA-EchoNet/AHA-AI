"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const old=require("./academy-teacher-142.cjs");
const {training,fit,evaluate,classify,words}=require("./academy-text-143.cjs");
const saved=require("./academy-143.json");
const probe=require("./academy-probe-143.json");
const train=training();

test("Training vocabulary and held-out sentences are separate",()=>{
  assert.equal(train.length,9720);
  assert.equal(train.length,saved.n);
  const sentences=new Set(train.flatMap(({x,y})=>[x,y]));
  assert.deepEqual([...new Set([...sentences].flatMap(words))].sort(),saved.model.vocab);
  assert.deepEqual(old.labels.map((_,i)=>probe.filter(([g])=>g===i).length),[6,6,6,6]);
  for(const [,x,y] of probe)assert.ok(!sentences.has(x)&&!sentences.has(y));
  for(const k of ["new","free","blind"])for(const {x,y} of old.bank(k))
    assert.ok(!sentences.has(x)&&!sentences.has(y));
});
test("Scores are finite and independent of sentence order",()=>{
  for(const [,x,y] of [...probe,[0,"",""],[0,"Åfjord","Ærfugl"]]){
    const r=classify(saved.model,x,y);
    assert.deepEqual(r,classify(saved.model,y,x));
    assert.ok(r.p.every(n=>Number.isFinite(n)&&n>=0));
    assert.ok(Math.abs(r.p.reduce((a,b)=>a+b)-1)<1e-10);
  }
});
test("Frozen weights and both training runs reproduce the confusion matrices",()=>{
  assert.deepEqual(evaluate(saved.model),saved.results);
  assert.deepEqual(evaluate(fit(train)),saved.results);
  assert.deepEqual(evaluate(fit(old.bank("varied"))),saved.control);
});

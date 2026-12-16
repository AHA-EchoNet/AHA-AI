"use strict";
const test=require("node:test"),assert=require("node:assert/strict");
const {training,probe,fit,extract,compare,evaluate}=require("./academy-roles-144.cjs");
const saved=require("./academy-144.json");
const m=saved.model;
test("Reproduce frozen and control measurements",()=>{
  assert.deepEqual(evaluate(m),saved.results);
  assert.deepEqual(evaluate(fit()),saved.results);
  assert.deepEqual(evaluate(fit(training(false))),saved.control);
});
test("Unseen terms, balanced comparisons, no identical training sentences",()=>{
  const seen=new Set(training().map(([s])=>s.toLowerCase()));
  assert.equal(seen.size,541);
  for(const {x,y} of probe()){
    assert.ok(!seen.has(x.toLowerCase())&&!seen.has(y.toLowerCase()));
    assert.equal(compare(m,x,y),compare(m,y,x));
  }
  for(const t of ["same","alternative","reverse"])assert.equal(probe().filter(r=>r.target===t).length,24);
});
test("Word order changes roles even with identical words",()=>{
  const s="Raset utløste sperringen.";
  assert.deepEqual(extract(m,s),{cause:"raset",effect:"sperringen"});
  assert.equal(compare(m,s,"Sperringen utløste raset."),"reverse");
  assert.equal(compare(m,s,"Sperringen skyldtes raset."),"same");
  assert.equal(compare(m,s,"Sperringen skyldtes ulykken."),"alternative");
});
test("Unsupported input and denial do not count as agreement",()=>{
  for(const s of ["","Raset førte ikke til sperringen","Raset kom etter sperringen","Raset og sperringen"])
    assert.equal(compare(m,s,"Raset førte til sperringen"),"unknown");
  assert.ok(saved.results.abstentions.every(Boolean));
});

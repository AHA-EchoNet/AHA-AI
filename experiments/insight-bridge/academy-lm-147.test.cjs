"use strict";
const test=require("node:test"),assert=require("node:assert/strict");
const lm=require("./academy-lm-147.cjs"),saved=require("./academy-147.json");
const model=lm.unpack(saved.weights);
test("147 short prompts and checkpoint integrity",()=>{
  assert.equal(model.flat().length,14040);
  assert.throws(()=>lm.unpack("bad"));
  for(const prompt of ["","Oslo","å"])assert.equal(lm.generate(model,prompt,50,()=>.5).length,50);
});
test("147 independent source paths and aligned metrics",()=>{
  const rows=[...require("./academy-corpus-146.json"),...require("./academy-corpus-147.json")];
  assert.equal(new Set(rows.map(x=>x.path)).size,340);
  assert.equal(rows.filter(x=>x.test).length,38);
  for(const r of [saved.metrics.original,saved.metrics.extra]){
    assert.equal(r.current.n,r.previous.n);
    assert.ok(r.current.bits<r.previous.bits);
  }
});
test("147 frozen evaluation with external HG sources",{skip:!process.env.HISTORY_GO_ROOT},()=>{
  assert.equal(new Set([...lm.train,...lm.test].map(x=>x.join())).size,343);
  assert.deepEqual(lm.evaluate(model),saved.metrics);
});

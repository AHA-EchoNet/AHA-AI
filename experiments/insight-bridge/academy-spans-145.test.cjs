"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const hg=require("./academy-hg-145.json");
const a=require("./academy-spans-145.cjs");
const frozen=require("./academy-145.json");
const m=frozen.model;

test("145: separate HG source files and normalized sentences",()=>{
  const train=new Set(hg.filter(r=>r.split==="train").map(r=>r.path));
  const testRows=hg.filter(r=>r.split==="test");
  assert.equal(train.size,6);
  assert.equal(testRows.length,6);
  for(const r of testRows)assert.ok(!train.has(r.path));
  const seen=new Set(a.training().map(r=>a.norm(r.s)));
  assert.equal(seen.size,692);
  for(const {s} of Object.values(a.probes()).flat())assert.ok(!seen.has(a.norm(s)));
});
test("145: training reproduces model, control and baseline",()=>{
  assert.deepEqual(a.run(),frozen);
});
test("145: retain both multiword spans in reverse order",()=>{
  assert.deepEqual(a.extract(m,"Bruddet på vannledningen skyldtes frost i jorda."),{
    cause:"frost i jorda",effect:"bruddet på vannledningen"});
});
test("145: guard is separate and handles explicit negatives",()=>{
  for(const {s} of a.probes().negatives)assert.equal(a.guarded(m,s),null);
  for(const s of ["","En ting","ord ".repeat(65)])assert.equal(a.extract(m,s),null);
  assert.equal(frozen.results.negatives.exact,6);
  assert.deepEqual(frozen.guarded.hg,frozen.results.hg);
});

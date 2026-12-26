"use strict";
const test=require("node:test"),a=require("node:assert/strict");
const st=require("./academy-structure-154.cjs"),model=require("./academy-154.json");
const lm=require("./academy-lm-154.cjs"),g=require("./academy-lm-152.cjs").open(require("./academy-lm-151.cjs").open());
test("154 class transition totals",()=>{
  for(const {total,...counts} of Object.values(model.rows))a.equal(total,Object.values(counts).reduce((x,y)=>x+y));
  a.equal(model.rows["^^^"].total,model.count);
});
test("154 class abstraction and word order",()=>{
  const score=s=>st.syntax(model,s.split(" "));
  a.equal(score("parken er i byen"),score("huset er i byen"));
  a.ok(score("her ligger den gamle skolen")>score("her den ligger gamle skolen"));
  a.ok(Number.isFinite(score("xxzy qz")));
});
test("154 rejects incompatible model and handles unknown starts",()=>{
  a.throws(()=>lm.generate(g,"her",154,"",{...model,version:1}));
  a.equal(lm.generate(g,"zzzzzzzz").reason,"unknown");
  a.equal(lm.generate(g,"").reason,"length");
});
test("154 two sentences and bounded background",()=>{
  const s="og ".repeat(32)+"kirken";
  const r=lm.generate(g,"stedet",154,s);
  a.deepEqual(r,lm.generate(g,"stedet",154,"skip "+s));
  a.equal(r.lines.length,2);
  a.equal(r.text,r.lines.join(" "));
});
if(process.env.AUDIT_154==="1"){
  test("154 retrain",()=>a.deepEqual(st.fit(st.training()),model));
  test("154 reproduce",()=>a.deepEqual(require("./academy-eval-154.cjs").evaluate(),require("./academy-metrics-154.json")));
}

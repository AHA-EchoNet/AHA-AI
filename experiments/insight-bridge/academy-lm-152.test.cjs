"use strict";
const test=require("node:test"),a=require("node:assert/strict");
const base=require("./academy-lm-151.cjs"),lm=require("./academy-lm-152.cjs");
const data=require("./academy-152.json"),m=base.open(),g=lm.open(m);
test("15.2 trained graph",()=>{
  a.equal(g.graph.size,4688);
  const sizes=[...g.graph.values()].map(r=>r.size);
  a.ok(sizes.every(n=>n>0&&n<=24));
  a.equal(sizes.reduce((a,b)=>a+b),70596);
});
test("15.2 rejects incompatible and invalid weights",()=>{
  a.throws(()=>lm.open(m,{...data,documents:0}));
  for(const row of [[3,3,1],[3,4,-1],[3,4,1,4,2],[3,4]])a.throws(()=>lm.open(m,{...data,rows:[row]}));
});
test("15.2 bounded context and no direct echoes in related terms",()=>{
  const tail="og ".repeat(31)+"kirken";
  a.deepEqual(lm.profile(g,"jernbanen "+tail),lm.profile(g,tail));
  a.ok(lm.related(g,tail).length);
  a.ok(!lm.related(g,tail).includes("kirken"));
  a.notDeepEqual(lm.related(g,"jernbanen"),lm.related(g,tail));
});
test("15.2 neutral context retains 15.1 result and unknown handling",()=>{
  for(const p of ["i dag","zzzzzzz"])a.deepEqual(lm.generate(g,p,152),base.generate(m,p,152));
});
test("15.2 repeatable contextual generation",()=>{
  const sample=bg=>lm.generate(g,"stedet",152,bg);
  a.deepEqual(sample("kirken"),sample("kirken"));
  a.notEqual(sample("kirken kirkegård prest").text,sample("film kino publikum").text);
});
if(process.env.AUDIT_152==="1"){
  test("15.2 rebuild on training split only",()=>a.deepEqual(lm.fit(m,require("./academy-data-151.cjs").training().docs),data));
  test("15.2 reproduce held-out scores and probes",()=>a.deepEqual(require("./academy-eval-152.cjs").evaluate(g),require("./academy-metrics-152.json")));
}

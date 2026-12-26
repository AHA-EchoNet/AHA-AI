"use strict";
const test=require("node:test"),a=require("node:assert/strict"),lm=require("./academy-lm-155.cjs"),d=require("./academy-155.json");
const g=require("./academy-lm-152.cjs").open(require("./academy-lm-151.cjs").open());
test("155 source split",()=>{
 const train=new Set(require("./academy-data-148.cjs").places.filter(x=>!x.test).map(x=>x.sha));
 a.ok(d.sources.every(s=>train.has(s.sha)&&s.count>0));
 a.equal(d.added,d.sources.reduce((n,s)=>n+s.count,0));
});
test("155 role inventory",()=>{
 for(const [id,r] of Object.entries(d.roles))a.ok(g.m.vocab[id]&&["B","N","V"].includes(r));
 const sample=require("./academy-check-155.cjs").check(g);
 a.deepEqual(sample.map(r=>[r.covered,r.errors.length]),[[19,1],[17,0],[4,1]]);
});
test("155 editorial draft",()=>{
 const brief={methodId:"test",topic:"kirken kirkegård prest",opening:"stedet"};
 const r=lm.draft(g,brief);
 a.equal(r.status,"draft");a.equal(r.requiresReview,true);a.equal(r.methodId,"test");
 a.equal(r.text,lm.generate(g,brief.opening,155,brief.topic).text);
 a.equal(lm.draft(g,{...brief,opening:"zzzzzz"}).status,"incomplete");
 a.throws(()=>lm.draft(g,{...brief,topic:""}));
});
test("155 version check",()=>a.throws(()=>lm.generate(g,"her",155,"",{version:1})));
if(process.env.AUDIT_155==="1"){
 test("155 rebuild",()=>{const t=require("./academy-roles-155.cjs");a.deepEqual(t.fit(g.m,t.training()),d)});
 test("155 reproduce",()=>a.deepEqual(require("./academy-eval-155.cjs").evaluate(),require("./academy-metrics-155.json")));
}

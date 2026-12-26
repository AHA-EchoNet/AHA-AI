"use strict";
const test=require("node:test"),a=require("node:assert/strict"),lm=require("./academy-lm-156.cjs");
const g=require("./academy-lm-152.cjs").open(require("./academy-lm-151.cjs").open());
test("156 contextual roles",()=>{
 const r=require("./academy-context-156.cjs").check(g);
 a.deepEqual([r.n,r.before,r.after],[24,7,20]);
});
test("156 different roles in one line",()=>{
 a.deepEqual(lm.analyze(g,"En lærer sier at vi lærer norsk").filter(t=>t.word==="lærer").map(t=>t.role),["N","V"]);
});
test("156 reproducible and invalid input",()=>{
 const r=lm.generate(g,"stedet",156,"kino film");
 a.equal(r.lines.length,2);
 a.deepEqual(r,lm.generate(g,"stedet",156,"kino film"));
 a.equal(lm.generate(g,"").reason,"length");
});
if(process.env.AUDIT_156==="1")test("156 reproduce",()=>a.deepEqual(require("./academy-eval-156.cjs").evaluate(),require("./academy-metrics-156.json")));

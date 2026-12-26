"use strict";
const test=require("node:test"),a=require("node:assert/strict"),g=require("./academy-lm-152.cjs").open(require("./academy-lm-151.cjs").open()),{generate}=require("./academy-paragraph-158.cjs");
test("158 draft is reproducible and review is mandatory",()=>{
 const r=generate(g,"stedet",158,"kirken kirkegård prest");
 a.equal(r.lines.length,3);a.equal(r.status,"draft");a.equal(r.requiresReview,true);a.equal(r.text,r.lines.join(" "));a.deepEqual(r,generate(g,"stedet",158,"kirken kirkegård prest"));
});
test("158 incomplete unknown opening",()=>a.equal(generate(g,"zzzzzzz").status,"incomplete"));
if(process.env.AUDIT_158==="1")test("158 recreate evaluation",()=>a.deepEqual(require("./academy-eval-158.cjs").evaluate(),require("./academy-metrics-158.json")));

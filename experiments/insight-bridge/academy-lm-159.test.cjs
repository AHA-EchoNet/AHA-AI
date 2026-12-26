"use strict";
const test=require("node:test"),a=require("node:assert/strict"),d=require("./academy-159.json");
test("159 source split and counts",()=>{
 const train=new Map(require("./academy-data-148.cjs").places.filter(x=>!x.test).map(x=>[x.path,x.sha]));
 a.ok(d.sources.every(s=>train.get(s.path)===s.sha&&s.count>0));
 a.equal(d.added,d.sources.reduce((n,s)=>n+s.count,0));
 a.ok(d.testDocuments>0&&d.documents>d.previousDocuments);
});
if(process.env.AUDIT_159==="1")test("159 reproduce corpus and strict holdout",()=>a.deepEqual(require("./academy-corpus-159.cjs").collect().meta,d));

"use strict";
const test=require("node:test"),a=require("node:assert/strict"),lm=require("./academy-neural-160.cjs"),d=require("./academy-160.json"),m=require("./academy-metrics-160.json");
test("160 checkpoint, normalization and bounded context",()=>{
 const w=lm.open(),p=lm.predict(w,"kirken");
 a.ok(p.every(x=>x>0&&Number.isFinite(x)));a.ok(Math.abs(p.reduce((a,b)=>a+b)-1)<1e-12);
 const s="a".repeat(32);a.deepEqual(lm.predict(w,"b"+s),lm.predict(w,s));
 a.throws(()=>lm.open({...d,version:0}));
 a.throws(()=>lm.open({...d,weights:[]}));
});
test("160 deterministic sampling and metrics linked to corpus",()=>{
 const w=lm.open(),r=lm.generate(w,"kirken ",160,30);
 a.equal(r.length,37);a.equal(r,lm.generate(w,"kirken ",160,30));
 const corpus=require("./academy-159.json");a.equal(m.trainDigest,corpus.trainDigest);a.equal(m.testDigest,corpus.testDigest);a.equal(d.trainDigest,corpus.trainDigest);
 a.equal(m.test.characters,corpus.testCharacters);a.ok(m.validation.bits<m.initialValidation.bits);
 a.equal(m.parameters,w.flat(2).length);
});

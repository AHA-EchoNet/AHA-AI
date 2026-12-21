"use strict";
const test=require("node:test"),a=require("node:assert/strict");
const lm=require("./academy-lm-153.cjs"),ctx=require("./academy-lm-152.cjs");
const g=ctx.open(require("./academy-lm-151.cjs").open()),data=require("./academy-153.json");
const bg="kirken kirkegård prest";
test("153 finite boundaries and incomplete subclauses",()=>{
  a.equal(lm.faults(["her","er","en","kirke"]),0);
  a.equal(lm.faults(["hvordan","hang","de","sammen"]),0);
  for(const t of ["i på","en blir","viser er","hvordan en kirke"])a.ok(lm.faults(t.split(" ")));
});
test("153 paragraph, unknown and length",()=>{
  const r=lm.generate(g,"stedet",153,bg);
  a.equal(r.lines.length,2);a.equal(r.text,r.lines.join(" "));
  a.deepEqual(r,lm.generate(g,"stedet",153,bg));
  a.equal(lm.generate(g,"zzzzzz").reason,"unknown");
  a.equal(lm.generate(g,"ord ".repeat(9)).reason,"length");
});
test("153 controlled mode uses a real pair or abstains",()=>{
  const x=lm.guided(g,bg);
  a.ok(data.pairs.some(([a,b,n])=>a+" og "+b===x.pair&&x.documents===n));
  a.ok(x.text.endsWith("?"));
  a.equal(lm.guided(g,"zzzzzz").reason,"no-pair");
  a.throws(()=>lm.guided(g,bg,1,{...data,version:0}));
});
test("153 document deduplication for pair counts",()=>{
  const {fit}=require("./academy-pairs-153.cjs");
  a.deepEqual(fit(["kunst og kultur. Kunst og kultur.","Kunst og kultur."]).pairs,[["kunst","kultur",2]]);
});
if(process.env.AUDIT_153==="1"){
  test("153 retrain",()=>a.deepEqual(require("./academy-pairs-153.cjs").fit(require("./academy-data-151.cjs").training().docs),data));
  test("153 benchmark",()=>a.deepEqual(require("./academy-eval-153.cjs").evaluate(),require("./academy-metrics-153.json")));
}

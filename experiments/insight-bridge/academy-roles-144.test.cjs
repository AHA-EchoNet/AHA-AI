"use strict";
const test=require("node:test"),assert=require("node:assert/strict");
const {training,probe,fit,extract,compare,evaluate}=require("./academy-roles-144.cjs");
const saved=require("./academy-144.json");
const m=saved.model;
test("Reproduce frozen and control measurements",()=>{
  assert.deepEqual(evaluate(m),saved.results);
  assert.deepEqual(evaluate(fit()),saved.results);
  assert.deepEqual(evaluate(fit(training(false))),saved.control);
});
test("Unseen terms, balanced comparisons, no identical training sentences",()=>{
  const seen=new Set(training().map(([s])=>s.toLowerCase()));
  assert.equal(seen.size,541);
  for(const {x,y} of probe()){
    assert.ok(!seen.has(x.toLowerCase())&&!seen.has(y.toLowerCase()));
    assert.equal(compare(m,x,y),compare(m,y,x));
  }
  for(const t of ["same","alternative","reverse"])assert.equal(probe().filter(r=>r.target===t).length,24);
});
test("Word order changes roles even with identical words",()=>{
  const s="Raset utløste sperringen.";
  assert.deepEqual(extract(m,s),{cause:"raset",effect:"sperringen"});
  assert.equal(compare(m,s,"Sperringen utløste raset."),"reverse");
  assert.equal(compare(m,s,"Sperringen skyldtes raset."),"same");
  assert.equal(compare(m,s,"Sperringen skyldtes ulykken."),"alternative");
});
test("Unsupported input and denial do not count as agreement",()=>{
  for(const s of ["","Raset førte ikke til sperringen","Raset kom etter sperringen","Raset og sperringen"])
    assert.equal(compare(m,s,"Raset førte til sperringen"),"unknown");
  assert.ok(saved.results.abstentions.every(Boolean));
});

{
"use strict";
const test=require("node:test"),assert=require("node:assert/strict");
const {sourceTokens,trainingExample,extract,extractAnchored,fit,training}=require("./academy-roles-144.cjs");
const saved=require("./academy-144.json");
test("Original source offsets and repeated words are not their first occurrence",()=>{
  const s="💡 Raset ble nevnt. Raset førte til sperringen.";
  const words=sourceTokens(s),causes=words.filter(t=>t.word==="raset"),effect=words.find(t=>t.word==="sperringen");
  assert.equal(causes.length,2);
  assert.equal(s.slice(causes[1].start_utf16,causes[1].end_utf16),"Raset");
  const actual=trainingExample([s,causes[1],effect]).indices;
  const old=trainingExample([s,"raset","sperringen"]).indices;
  assert.equal(actual[0],words.indexOf(causes[1]));
  assert.notEqual(actual[0],old[0]);assert.equal(actual[1],old[1]);
});
test("Anchors preserve original composed and decomposed letter code units",()=>{
  const s="Åpningen utløste køen.";
  const t=sourceTokens(s);
  assert.equal(t[0].quote,"Åpningen");assert.equal(t[0].word,"åpningen");
  assert.deepEqual(trainingExample([s,t[0],t[2]]).indices,[0,2]);
});
test("Reject mismatched quote, partial token, absent target and incomplete pair",()=>{
  const s="Raset skapte køen.",[a,,b]=sourceTokens(s);
  for(const wrong of [{...a,quote:"Sperringen"},{...a,start_utf16:1,quote:"aset"},
      {...a,start_utf16:-1},{},"unseen",null])
    assert.throws(()=>trainingExample([s,wrong,b]));
  assert.throws(()=>trainingExample([s,a]));
  assert.deepEqual(trainingExample([s,null,null]).indices,[3,3]);
});
test("Legacy frozen model and fit unchanged; anchored proposals never certify truth",()=>{
  const s="Raset utløste sperringen.",legacy=extract(saved.model,s),typed=extractAnchored(saved.model,s);
  assert.equal(typed.cause.word,legacy.cause);assert.equal(typed.effect.word,legacy.effect);
  for(const v of [typed.cause,typed.effect])assert.equal(s.slice(v.start_utf16,v.end_utf16),v.quote);
  assert.equal(typed.causality_verified,false);
  assert.equal(typed.interpretation_status,"unreviewed_candidate");
  assert.equal(extractAnchored(saved.model,"Raset og sperringen"),null);
  assert.deepEqual(fit(training()),saved.model);
});

}

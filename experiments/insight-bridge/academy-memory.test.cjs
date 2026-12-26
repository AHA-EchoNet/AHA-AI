"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const {review}=require("./academy-memory.cjs");
const event="strømbruddet",venue="hallen";
test("Only compare actual explanations, never elevate a hypothesis",()=>{
  const result=review({venue,parts:["rekkefølge","annen","ukjent","hypotese","avvist"].map(kind=>({kind,event}))});
  assert.deepEqual(result.excluded,[1,2,3]);
  assert.equal(result.comparisons.length,1);
  const pair=result.comparisons[0];
  assert.deepEqual([pair.earlier,pair.later,pair.relation,pair.tentative],[4,5,"conditional_conflict",true]);
  assert.equal(result.contradiction_verified,false);
});
test("Reject invalid and oversized cases",()=>{
  const parts=[{kind:"påstand",event}];
  for(const input of [{venue,parts:[]},{venue,parts:Array(13).fill(parts[0])},
    {venue:"unknown",parts},{venue,parts:[{kind:"påstand",event:"unknown"}]}]){
    assert.throws(()=>review(input));
  }
});
test("Twelve statements give at most 66 comparisons, no independent confirmation",()=>{
  const r=review({venue,parts:Array(12).fill({kind:"dokumenthenvisning",event})});
  assert.equal(r.comparisons.length,66);
  assert.ok(r.comparisons.every(p=>p.relation==="compatible_polarity"));
  assert.equal(r.truth_verified,false);
});

"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const {discover}=require("./tension-discovery.cjs");
const {evaluate,evaluateWithSignals}=require("./insight-bridge.cjs");
const {fixture,hash}=require("./cross-domain-fixture.cjs");
const root=process.env.AHA_UPSTREAM_ROOT;
if(!root)throw Error("AHA_UPSTREAM_ROOT required");
function sample(){
  const f=fixture().fixture,s=f.sources[1],c=s.candidates[0];
  const first="Alle rapporter brukte felles nøkkeltall for sammenligning.";
  const second="Lokale forklaringer og avvik var ikke tilgjengelige i rapportene.";
  s.source_text="I en oppdiktet skole brukte teamene faste rapporter. "+first+" "+second;
  s.source_sha256=hash(s.source_text);
  c.insight="En delt rapportstruktur kombinerer ikke sammenlignbare nøkkeltall med rom for lokale forklaringer og avvik.";
  c.abstraction="Knytter standardiserte nøkkeltall til fraværet av lokale forklaringer i rapportene.";
  c.evidence=[{quote:first,role:"supports"},{quote:second,role:"supports"}];
  c.why_it_matters="Rapporters lokale fleksibilitet må vurderes ut fra hvilke forklaringer som faktisk er tilgjengelige.";
  return {fixture:f,prior_candidate_ids:["demo-film:0"],incoming_source_ids:["demo-school"]};
}
test("retrieve potential polarity challenge using actual upstream classifier",()=>{
  const input=sample(),before=JSON.stringify(input),r=discover(root,input);
  assert.equal(r.new_challenges.length,1,JSON.stringify({r,gate:evaluateWithSignals(root,input.fixture)}));
  const c=r.new_challenges[0];
  assert.equal(c.prior.candidate_id,"demo-film:0");
  assert.equal(c.incoming.candidate_id,"demo-school:0");
  assert.ok(c.signals.includes("polarity_conflict"));
  assert.equal(c.contradiction_verified,false);
  assert.equal(c.revision_allowed,false);
  assert.equal(r.canonical_write,false);
  assert.equal(JSON.stringify(input),before);
  for(const side of [c.prior,c.incoming]){
    const s=input.fixture.sources.find(s=>s.id===side.source_id);
    for(const e of side.evidence)assert.equal(s.source_text.slice(e.start_utf16,e.end_utf16),e.quote);
  }
  assert.equal(discover(root,input,r.next_keys).new_challenges.length,0);
  assert.equal(discover(root,input,r.next_keys).unchanged_count,1);
});
test("equivalence without conflict is not a dialectical challenge",()=>{
  const input=sample();input.fixture=fixture().fixture;
  assert.equal(discover(root,input).new_challenges.length,0);
});
test("ambiguous evidence location suppresses a challenge",()=>{
  const input=sample(),s=input.fixture.sources[1];
  s.source_text+=" "+s.candidates[0].evidence[0].quote;
  s.source_sha256=hash(s.source_text);
  assert.equal(discover(root,input).new_challenges.length,0);
});
test("fabricated quotes are not accepted for tension retrieval",()=>{
  const input=sample();input.fixture.sources[1].candidates[0].evidence[0].quote="Oppdiktet sitat.";
  assert.equal(discover(root,input).new_challenges.length,0);
});
test("invalid checkpoint and overlapping source selection fail closed",()=>{
  assert.throws(()=>discover(root,sample(),["invalid"]),/checkpoint/);
  const input=sample();input.incoming_source_ids.push("demo-film");
  assert.throws(()=>discover(root,input),/disjoint/);
});
test("existing bridge report retains its public shape",()=>{
  const input=sample().fixture;
  const {heuristic_signals,...rest}=evaluateWithSignals(root,input);
  assert.ok(heuristic_signals.length);
  assert.deepEqual(rest,evaluate(root,input));
});

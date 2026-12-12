"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const corpus=require("./dialectical-quality-cases.json");
const {makeFixture,measure}=require("./dialectical-quality-baseline.cjs");
const {screen,review}=require("./dialectical-semantic-screen.cjs");
const root=process.env.AHA_UPSTREAM_ROOT;
if(!root)throw Error("AHA_UPSTREAM_ROOT required");
function input(c){return {fixture:makeFixture(c),prior_candidate_ids:["demo-prior:0"],incoming_source_ids:["demo-incoming"]};}
function caseBy(id){return corpus.cases.find(c=>c.id===id);}
function reply(p,relation="new_condition"){return {request_id:p.request_id,relation,
  contribution:"Undersøk hvilken rolle betingelsene spiller før observasjonene generaliseres.",
  reason:"Forskjellige betingelser kan være relevante for tolkningen.",
  prior_evidence_index:0,incoming_evidence_index:0,
  open_question:"Hvilken betingelse skiller tilfellene?",uncertainty:"Eksemplene beviser ikke en årsak."};}
test("broader screening retrieves missed positive cases without calling them insights",()=>{
  const baseline=measure(root);
  const rows=corpus.cases.map(c=>({id:c.id,expected:c.worth_review,screened:screen(root,input(c)).packets.length>0}));
  const found=rows.filter(r=>r.expected&&r.screened).length;
  const negative=rows.filter(r=>!r.expected&&r.screened).length;
  assert.equal(found,6);
  assert.ok(found>baseline.counts.TP);
  assert.ok(negative>0);
  console.log("DIALECTICAL_SCREEN "+JSON.stringify({rows,found,negative,total:rows.length,semantic_quality_measured:false}));
});
test("supplied reviewer can suppress lexical false positive",async()=>{
  const i=input(caseBy("negation-irrelevant"));
  assert.equal(screen(root,i).packets.length,1);
  const r=await review(root,i,p=>({...reply(p,"unrelated"),contribution:null,open_question:null,prior_evidence_index:null,incoming_evidence_index:null}));
  assert.equal(r.results[0].status,"suppressed_by_supplied_review");
  assert.equal("contribution" in r.results[0],false);
  assert.equal(r.truth_verified,false);
});
test("missed context condition reaches reviewer and receives source-bound proposal",async()=>{
  const i=input(caseBy("psychology-condition")),before=JSON.stringify(i);
  const r=await review(root,i,reply);
  assert.equal(r.results.length,1);
  const c=r.results[0];
  assert.equal(c.status,"candidate_for_human_review");
  assert.equal(c.revision_allowed,false);
  assert.equal(c.semantic_value_verified,false);
  assert.equal(c.prior_evidence.quote,i.fixture.sources[0].candidates[0].evidence[0].quote);
  assert.equal(c.incoming_evidence.quote,i.fixture.sources[1].candidates[0].evidence[0].quote);
  assert.equal(r.canonical_write,false);
  assert.equal(r.persistent_write,false);
  assert.equal(JSON.stringify(i),before);
  const replay=await review(root,i,()=>{throw Error("duplicate review");},r.next_keys);
  assert.equal(replay.results.length,0);
});
test("reject missing reviewer, stale response, invented evidence and repeated claim",async()=>{
  const i=input(caseBy("film-scope"));
  await assert.rejects(review(root,i,null),/reviewer required/);
  await assert.rejects(review(root,i,p=>({...reply(p),request_id:"wrong"})),/stale/);
  await assert.rejects(review(root,i,p=>({...reply(p),incoming_evidence_index:99})),/anchor/);
  await assert.rejects(review(root,i,p=>({...reply(p),contribution:p.prior.claim})),/repeats/);
});
test("ineligible evidence does not enter semantic review",()=>{
  const i=input(caseBy("film-scope"));
  i.fixture.sources[1].candidates[0].evidence[0].quote="Oppdiktet sitat.";
  assert.equal(screen(root,i).packets.length,0);
});

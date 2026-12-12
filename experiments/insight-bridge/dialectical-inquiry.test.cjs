"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const {prepare,propose}=require("./dialectical-inquiry.cjs");
const {discover}=require("./tension-discovery.cjs");
const {fixture,hash}=require("./cross-domain-fixture.cjs");
const root=process.env.AHA_UPSTREAM_ROOT;
if(!root)throw Error("AHA_UPSTREAM_ROOT required");
function input(){
  const f=fixture().fixture;
  const a=f.sources[0],b=f.sources[1];
  const first="Alle rapporter brukte felles nøkkeltall for sammenligning.";
  const second="Lokale forklaringer og avvik var ikke tilgjengelige i rapportene.";
  b.source_text="I en oppdiktet skole brukte teamene faste rapporter. "+first+" "+second;
  b.source_sha256=hash(b.source_text);
  Object.assign(b.candidates[0],{
    insight:"En delt rapportstruktur kombinerer ikke sammenlignbare nøkkeltall med rom for lokale forklaringer og avvik.",
    abstraction:"Knytter standardiserte nøkkeltall til fraværet av lokale forklaringer i rapportene.",
    evidence:[{quote:first,role:"supports"},{quote:second,role:"supports"}],
    why_it_matters:"Rapporters lokale fleksibilitet må vurderes ut fra hvilke forklaringer som faktisk er tilgjengelige."
  });
  const p=(claim,context,polarity)=>({claim,subject:"standardized-reporting",predicate:"local-flexibility",
    context,conditions:[],quantifier:"unspecified",polarity});
  return {fixture:f,prior_candidate_id:"demo-film:0",incoming_candidate_id:"demo-school:0",
    prior:p(a.candidates[0].insight,"film",true),incoming:p(b.candidates[0].insight,"school",false)};
}
function proposal(i,q){
  return {inquiry_id:q.inquiry_id,outcome:"revise",prior_evidence_index:1,incoming_evidence_index:1,
    tension:"En felles mal er ikke nødvendigvis tilstrekkelig for lokal fleksibilitet.",
    alternative:"Det kan være fritekstfeltets utforming snarere enn fagområdet som er avgjørende.",
    claim:"En felles rapportstruktur kan kombinere sammenlignbarhet og lokal fleksibilitet når det finnes rom for lokale forklaringer.",
    preserved:"Felles nøkkeltall kan brukes for sammenligning.",
    changed:"Lokal fleksibilitet er en betingelse som må sikres i utformingen.",
    open_question:"Hva skjer når rapportmalen har fritekstfelt, men mottakeren ikke bruker dem?",
    uncertainty:"To oppdiktede eksempler kan ikke etablere en generell årsak."};
}
test("discovery to assessment to reviewable revision with old and new source evidence",()=>{
  const i=input(),before=JSON.stringify(i);
  const d=discover(root,{fixture:i.fixture,prior_candidate_ids:[i.prior_candidate_id],incoming_source_ids:["demo-school"]});
  assert.equal(d.new_challenges.length,1);
  const q=prepare(root,i);
  assert.equal(q.assessment.assessment.relation,"context_difference");
  assert.equal(q.status,"inquiry_for_review");
  const p=proposal(i,q),r=propose(root,i,p);
  assert.equal(r.assessment_id,q.assessment.assessment_id);
  assert.equal(r.history.history.length,2);
  assert.equal(r.history.history[0].claim,i.prior.claim);
  assert.equal(r.history.history[1].claim,p.claim);
  assert.equal(r.history.history[1].parent_id,r.history.history[0].revision_id);
  assert.equal(r.prior_evidence.quote,i.fixture.sources[0].candidates[0].evidence[1].quote);
  assert.equal(r.incoming_evidence.quote,i.fixture.sources[1].candidates[0].evidence[1].quote);
  assert.equal(r.semantic_value_verified,false);
  assert.equal(r.canonical_write,false);
  assert.equal(r.persistent_write,false);
  assert.equal(r.model_called,false);
  assert.equal(JSON.stringify(i),before);
  assert.deepEqual(propose(root,i,p),r);
});
test("unrelated propositions yield no inquiry or revision",()=>{
  const i=input();i.incoming.predicate="report-accuracy";
  const q=prepare(root,i);
  assert.equal(q.status,"no_inquiry");assert.equal(q.question,null);
  assert.throws(()=>propose(root,i,proposal(i,q)),/Unrelated/);
});
test("source edits invalidate an old proposal even when claim remains the same",()=>{
  const i=input(),q=prepare(root,i),p=proposal(i,q);
  const s=i.fixture.sources[1];s.source_text+=" Et nytt avsnitt.";s.source_sha256=hash(s.source_text);
  assert.throws(()=>propose(root,i,p),/Stale/);
});
test("scope uncertainty can be retained without forced synthesis",()=>{
  const i=input();i.incoming.context=i.prior.context;
  const q=prepare(root,i),p=proposal(i,q);
  assert.equal(q.assessment.assessment.relation,"unresolved_quantifier");
  assert.throws(()=>propose(root,i,p),/Resolve the scope/);
  p.outcome="unresolved";p.claim=i.prior.claim;
  const r=propose(root,i,p);
  assert.equal(r.history.history[1].outcome,"unresolved");
  assert.equal(r.history.history[1].claim,i.prior.claim);
});
test("context difference does not justify withdrawal",()=>{
  const i=input(),q=prepare(root,i),p=proposal(i,q);
  p.outcome="withdraw";p.claim=null;
  assert.throws(()=>propose(root,i,p),/Withdrawal requires/);
});
test("withdrawal permitted as unverified proposal after conditional conflict",()=>{
  const i=input();i.prior.context=i.incoming.context="project-reporting";
  i.prior.quantifier="all";i.incoming.quantifier="some";
  const q=prepare(root,i),p=proposal(i,q);
  assert.equal(q.assessment.assessment.relation,"conditional_conflict");
  p.outcome="withdraw";p.claim=null;
  const r=propose(root,i,p);assert.equal(r.history.history[1].claim,null);
  assert.equal(r.truth_verified,false);
});
test("reject missing supporting anchors, empty uncertainty and pseudo-alternatives",()=>{
  const i=input(),q=prepare(root,i),p=proposal(i,q);
  assert.throws(()=>propose(root,i,{...p,incoming_evidence_index:99}),/evidence selection/);
  assert.throws(()=>propose(root,i,{...p,uncertainty:""}),/Invalid proposal text/);
  assert.throws(()=>propose(root,i,{...p,alternative:p.tension}),/Alternative/);
  assert.throws(()=>propose(root,i,{...p,changed:p.preserved}),/preserved/);
});

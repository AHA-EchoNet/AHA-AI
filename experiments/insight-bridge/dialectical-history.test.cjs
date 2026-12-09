"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const {develop}=require("./dialectical-history.cjs");
const {fixture,hash}=require("./cross-domain-fixture.cjs");
const root=process.env.AHA_UPSTREAM_ROOT;
if(!root)throw Error("AHA_UPSTREAM_ROOT required");
function sample(){
  const f=fixture().fixture;
  const quote="I en oppdiktet evaluering ble fritekstfeltene aldri lest av beslutningstakerne.";
  f.sources[1].source_text+=" "+quote;
  f.sources[1].source_sha256=hash(f.sources[1].source_text);
  return {fixture:f,initial_candidate_id:"demo-film:0",turns:[{
    source_id:"demo-school",quote,tension:"Et fleksibelt felt har liten praktisk verdi hvis mottakeren ignorerer det.",
    alternative:"Bruk av forklaringene i beslutninger kan være viktigere enn rapportens form.",
    outcome:"revise",claim:"En felles rapportstruktur kan kombinere sammenlignbarhet med lokal fleksibilitet dersom lokale forklaringer faktisk blir brukt.",
    preserved:"Felles nøkkeltall og lokale forklaringer kan eksistere i samme rapport.",
    changed:"Fleksible felter alene er ikke tilstrekkelige for praktisk lokal innflytelse.",
    open_question:"Hvordan påvirker beslutningstakernes bruk av fritekst resultatet?"
  }]};
}
test("new counterexample creates a child without erasing initial insight",()=>{
  const input=sample(),before=JSON.stringify(input),r=develop(root,input);
  assert.equal(JSON.stringify(input),before);
  assert.equal(r.history.length,2);
  const [old,next]=r.history;
  assert.equal(next.parent_id,old.revision_id);
  assert.notEqual(next.claim,old.claim);
  assert.equal(r.latest_revision_id,next.revision_id);
  assert.equal(r.truth_verified,false);
  assert.equal(r.canonical_write,false);
  assert.equal(r.persistent_write,false);
  assert.equal(next.evidence.role_verified,false);
  assert.equal(input.fixture.sources[1].source_text.slice(next.evidence.start_utf16,next.evidence.end_utf16),next.evidence.quote);
  assert.deepEqual(develop(root,input),r);
});
test("unresolved contradiction preserves earlier claim",()=>{
  const input=sample(),t=input.turns[0];
  t.outcome="unresolved";t.claim=input.fixture.sources[0].candidates[0].insight;
  assert.equal(develop(root,input).history[1].claim,t.claim);
});
test("withdrawal is possible without pretending to have a synthesis",()=>{
  const input=sample();input.turns[0].outcome="withdraw";input.turns[0].claim=null;
  assert.equal(develop(root,input).history[1].claim,null);
});
test("reject invented quotes and duplicate sources",()=>{
  const input=sample();input.turns[0].quote="Not in source";
  assert.throws(()=>develop(root,input),/quote/);
  const duplicate=sample();duplicate.turns.push({...duplicate.turns[0]});
  assert.throws(()=>develop(root,duplicate),/distinct source/);
});
test("reject unchanged revision and changed unresolved claim",()=>{
  const input=sample();input.turns[0].claim=input.fixture.sources[0].candidates[0].insight;
  assert.throws(()=>develop(root,input),/change claim/);
  const other=sample();other.turns[0].outcome="unresolved";
  assert.throws(()=>develop(root,other),/Preserve claim/);
});
test("multiple turns build a stable parent chain",()=>{
  const input=sample(),first=develop(root,input);
  const quote="I et tredje oppdiktet prosjekt vurderte ledelsen alle lokale avvik i et eget møte.";
  const source=structuredClone(input.fixture.sources[1]);
  source.id="demo-third";source.source_text+=" "+quote;source.source_sha256=hash(source.source_text);
  input.fixture.sources.push(source);
  input.turns.push({...input.turns[0],source_id:source.id,quote,
    outcome:"retain",claim:first.history[1].claim,tension:"Nye rutiner kan gjøre fritekst praktisk relevant.",
    alternative:"Møteprosessen kan forklare forskjellen.",changed:"Ingen endring av påstanden ennå.",
    open_question:"Hva skjer hvis avvik ikke behandles på møtet?"});
  const next=develop(root,input);
  assert.deepEqual(next.history.slice(0,2),first.history);
  assert.equal(next.history[2].parent_id,first.latest_revision_id);
});

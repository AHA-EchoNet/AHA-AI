"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const {compare,assess}=require("./dialectical-assessment.cjs");
const {fixture,hash}=require("./cross-domain-fixture.cjs");
const root=process.env.AHA_UPSTREAM_ROOT;
if(!root)throw Error("AHA_UPSTREAM_ROOT required");
function p(claim,extra={}){
  return {claim,subject:"standardized-reporting",predicate:"local-flexibility",context:"project-reporting",
    conditions:[],quantifier:"all",polarity:true,...extra};
}
const cases=[
  ["universal challenged by a narrower counterexample",
    p("All standardized reporting permits local flexibility."),
    p("Some standardized reporting without free text does not permit local flexibility.",{conditions:["without-free-text"],quantifier:"some",polarity:false}),"conditional_conflict"],
  ["two existential observations are not a contradiction",
    p("Some standardized reporting permits local flexibility.",{quantifier:"some"}),
    p("Some standardized reporting does not permit local flexibility.",{quantifier:"some",polarity:false}),"compatible_exceptions"],
  ["narrow universal does not refute broader existential",
    p("Some standardized reporting permits local flexibility.",{quantifier:"some"}),
    p("All standardized reporting without free text lacks local flexibility.",{conditions:["without-free-text"],polarity:false}),"unresolved_scope"],
  ["different contexts require transfer analysis",
    p("All film production reports permit local flexibility.",{context:"film"}),
    p("All school reports lack local flexibility.",{context:"school",polarity:false}),"context_difference"],
  ["different predicates do not become contradictory",
    p("All standardized reporting permits local flexibility."),
    p("No standardized reporting ensures accuracy.",{predicate:"accuracy",polarity:false}),"different_propositions"],
  ["opposite universal claims with nested scope",
    p("All standardized reporting permits local flexibility."),
    p("No standardized reporting without free text permits local flexibility.",{conditions:["without-free-text"],polarity:false}),"conditional_conflict"],
  ["ambiguous quantification remains open",
    p("Standardized reporting may permit local flexibility.",{quantifier:"unspecified"}),
    p("No standardized reporting permits local flexibility.",{polarity:false}),"unresolved_quantifier"],
  ["similar positive claims are not automatically new insights",
    p("All standardized reporting permits local flexibility."),
    p("Some standardized reporting with free text permits local flexibility.",{conditions:["with-free-text"],quantifier:"some"}),"compatible_polarity"],
  ["different condition sets do not prove disjointness",
    p("All standardized reporting in large teams permits local flexibility.",{conditions:["large-team"]}),
    p("All standardized reporting under time pressure lacks local flexibility.",{conditions:["time-pressure"],polarity:false}),"unresolved_scope"]
];
for(const [name,a,b,expected] of cases)test(name,()=>{
  const before=JSON.stringify([a,b]),result=compare(a,b);
  assert.equal(result.relation,expected);
  assert.equal(compare(b,a).relation,expected);
  assert.equal(result.annotations_verified,false);
  assert.equal(result.contradiction_verified,false);
  assert.equal(result.revision_allowed,false);
  assert.equal(JSON.stringify([a,b]),before);
});
function integrated(){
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
  return {fixture:f,prior_candidate_id:"demo-film:0",incoming_candidate_id:"demo-school:0",
    prior:p(a.candidates[0].insight,{context:"film",quantifier:"unspecified"}),
    incoming:p(b.candidates[0].insight,{context:"school",quantifier:"unspecified",polarity:false})};
}
test("real bridge: lexical opposition does not override different contexts",()=>{
  const input=integrated(),before=JSON.stringify(input),r=assess(root,input);
  assert.equal(r.assessment.relation,"context_difference");
  assert.equal(r.truth_verified,false);
  assert.equal(r.model_called,false);
  assert.equal(r.canonical_write,false);
  assert.equal(r.persistent_write,false);
  assert.equal(JSON.stringify(input),before);
  assert.deepEqual(assess(root,input),r);
  for(const side of [r.prior,r.incoming]){
    const s=input.fixture.sources.find(x=>x.id===side.source_id);
    for(const e of side.evidence)assert.equal(s.source_text.slice(e.start_utf16,e.end_utf16),e.quote);
  }
});
test("annotation must match the exact eligible claim",()=>{
  const input=integrated();input.incoming.claim="Invented claim.";
  assert.throws(()=>assess(root,input),/exact candidate claim/);
});
test("reject fabricated evidence and invalid semantic annotations",()=>{
  const input=integrated();input.fixture.sources[1].candidates[0].evidence[0].quote="Oppdiktet sitat.";
  assert.throws(()=>assess(root,input),/not eligible/);
  assert.throws(()=>compare(p("Test",{quantifier:"most"}),p("Test")),/quantifier/);
  assert.throws(()=>compare(p("Test",{conditions:["x","x"]}),p("Test")),/conditions/);
});
test("duplicate source cannot independently challenge itself",()=>{
  const input=integrated();input.incoming_candidate_id=input.prior_candidate_id;input.incoming=structuredClone(input.prior);
  assert.throws(()=>assess(root,input),/Distinct sources/);
});

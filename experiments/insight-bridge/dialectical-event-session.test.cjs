"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const {createSession}=require("./dialectical-event-session.cjs");
const {makeFixture}=require("./dialectical-quality-baseline.cjs");
const {hash}=require("./cross-domain-fixture.cjs");
const corpus=require("./dialectical-quality-cases.json");
const root=process.env.AHA_UPSTREAM_ROOT;
if(!root)throw Error("AHA_UPSTREAM_ROOT required");
function event(id="film-scope"){
  const c=corpus.cases.find(c=>c.id===id);
  return {type:"aha:ingested",origin:"user",input:{fixture:makeFixture(c),
    prior_candidate_ids:["demo-prior:0"],incoming_source_ids:["demo-incoming"]}};
}
function reply(p){
  return {request_id:p.request_id,relation:"new_condition",contribution:"Rammene kan flytte utforskningen til andre deler av oppgaven.",
    reason:"De to eksemplene viser ulike betingelser.",prior_evidence_index:0,incoming_evidence_index:0,
    open_question:"Hvilke betingelser begrenser eller åpner utforskning?",uncertainty:"Hypotese, ikke etablert årsak."};
}
test("default disabled, assistant and source-only events ignored",async()=>{
  let calls=0;
  const s=createSession(root,{reviewer:p=>{calls++;return reply(p);}});
  assert.equal(s.submit(event()).reason,"disabled");
  s.setEnabled(true);
  assert.equal(s.submit({...event(),origin:"assistant"}).reason,"ignored_event");
  assert.equal(s.submit({...event(),type:"aha:source-only"}).reason,"ignored_event");
  assert.equal((await s.drain()).outcome,"idle");assert.equal(calls,0);
});
test("new user event enters queue, not inbox, until reviewer returns",async()=>{
  const s=createSession(root,{reviewer:reply,enabled:true});
  const q=s.submit(event());
  assert.equal(q.pending,1);assert.equal(q.inbox.length,0);
  const r=await s.drain();
  assert.equal(r.outcome,"reviewed");assert.equal(r.pending,0);
  assert.equal(r.inbox.length,1);
  assert.equal(r.inbox[0].semantic_value_verified,false);
  assert.equal(r.canonical_write,false);assert.equal(r.persistent_write,false);
  assert.equal(s.submit(event()).changed,false);
  assert.equal((await s.drain()).outcome,"idle");
});
test("dismissal suppresses rediscovery and discussion is only a local disposition",async()=>{
  const s=createSession(root,{reviewer:reply,enabled:true});
  s.submit(event());const r=await s.drain();const id=r.inbox[0].request_id;
  assert.equal(s.respond(id,"discuss").inbox[0].disposition,"discuss");
  assert.equal(s.respond(id,"dismissed").inbox.length,0);
  s.submit(event("psychology-condition"));
  s.submit(event());
  assert.equal(s.status().inbox.length,0);
  assert.equal((await s.drain()).outcome,"idle");
});
test("new source bytes invalidate old proposals and queue fresh review",async()=>{
  const s=createSession(root,{reviewer:reply,enabled:true});
  s.submit(event());const before=await s.drain();
  const e=event(),source=e.input.fixture.sources[1];
  source.source_text+=" En ny merknad.";source.source_sha256=hash(source.source_text);
  const changed=s.submit(e);
  assert.equal(changed.inbox.length,0);assert.equal(changed.pending,1);
  const after=await s.drain();
  assert.notEqual(after.inbox[0].request_id,before.inbox[0].request_id);
});
test("overlapping drain is blocked and stale asynchronous result discarded",async()=>{
  let release;
  const s=createSession(root,{reviewer:p=>new Promise(resolve=>{release=()=>resolve(reply(p));}),enabled:true});
  s.submit(event());const running=s.drain();
  assert.equal((await s.drain()).outcome,"busy");
  s.submit(event("psychology-condition"));
  release();
  const result=await running;
  assert.equal(result.outcome,"stale_discarded");assert.equal(result.inbox.length,0);assert.equal(result.pending,1);
});
test("disable clears local state and discards pending reviewer output",async()=>{
  let release;
  const s=createSession(root,{reviewer:p=>new Promise(resolve=>{release=()=>resolve(reply(p));}),enabled:true});
  s.submit(event());const running=s.drain();
  s.setEnabled(false);release();
  const result=await running;
  assert.equal(result.outcome,"stale_discarded");assert.equal(result.completed_count,0);assert.equal(result.inbox.length,0);
  assert.equal(s.setEnabled(true).pending,0);
});
test("review failure leaves explicit retryable queue and invalid source changes fail closed",async()=>{
  let calls=0;
  const s=createSession(root,{reviewer:p=>{calls++;if(calls===1)throw Error("provider unavailable");return reply(p);},enabled:true});
  s.submit(event());
  assert.equal((await s.drain()).outcome,"review_failed");
  assert.equal(s.status().pending,1);
  const bad=event();bad.input.fixture.sources[1].source_text+=" changed";
  assert.throws(()=>s.submit(bad));
  assert.equal(s.status().pending,1);
  assert.equal((await s.drain()).outcome,"reviewed");
  assert.equal(calls,2);
});
test("semantic rejection never creates a visible insight",async()=>{
  const s=createSession(root,{enabled:true,reviewer:p=>({request_id:p.request_id,relation:"duplicate",
    contribution:null,reason:"Ingen ny forståelse.",prior_evidence_index:null,incoming_evidence_index:null,
    open_question:null,uncertainty:"Ingen vesentlig ny betingelse."})});
  s.submit(event("equivalent-rewording"));
  const r=await s.drain();
  assert.equal(r.outcome,"reviewed");assert.equal(r.inbox.length,0);assert.equal(r.pending,0);
});

test("discussion requires explicit selection and includes prior and new source claims",async()=>{
  const s=createSession(root,{reviewer:reply,enabled:true});
  const e=event();s.submit(e);const r=await s.drain();const id=r.inbox[0].request_id;
  assert.throws(()=>s.discussion(id),/Explicit discussion/);
  s.respond(id,"discuss");
  const d=s.discussion(id);
  assert.equal(d.prior.claim,e.input.fixture.sources[0].candidates[0].insight);
  assert.equal(d.incoming.claim,e.input.fixture.sources[1].candidates[0].insight);
  assert.equal(d.prior.source_sha256,e.input.fixture.sources[0].source_sha256);
  assert.equal(d.incoming.source_sha256,e.input.fixture.sources[1].source_sha256);
  assert.equal(d.question,r.inbox[0].open_question);
  assert.equal(d.trigger_ingest,false);assert.equal(d.model_called,false);
  assert.equal(d.canonical_write,false);assert.equal(d.persistent_write,false);
  assert.equal(d.truth_verified,false);
  assert.equal(d.prior.evidence[0].role_verified,false);
  d.proposal.contribution="mutated";
  assert.equal(s.discussion(id).proposal.contribution,r.inbox[0].contribution);
  s.respond(id,"dismissed");assert.throws(()=>s.discussion(id),/Explicit discussion/);
});
test("discussion cannot open a superseded or cleared insight",async()=>{
  const s=createSession(root,{reviewer:reply,enabled:true});
  s.submit(event());const r=await s.drain();const id=r.inbox[0].request_id;s.respond(id,"discuss");
  s.submit(event("psychology-condition"));
  assert.throws(()=>s.discussion(id),/No current discussion/);
  s.setEnabled(false);assert.throws(()=>s.discussion(id),/No current discussion/);
});

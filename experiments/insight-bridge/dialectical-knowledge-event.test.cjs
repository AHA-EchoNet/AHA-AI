"use strict";
const test=require("node:test"),assert=require("node:assert/strict");
const {encounter}=require("./dialectical-knowledge-event.cjs");
const {demo}=require("./dialectical-chat-demo.cjs");
const root=process.env.AHA_UPSTREAM_ROOT;
if(!root)throw Error("AHA_UPSTREAM_ROOT required");
test("encounter produces a source-bound proposal with the existing discussion identity",async()=>{
  const result=await encounter(root,"film-reading");
  assert.equal(result.event.origin,"approved_source");
  assert.equal(result.event.type,"aha:ingested");
  assert.equal(result.insight.proposal.request_id,(await demo(root)).proposal.request_id);
  assert.ok(result.event.source_text.includes(result.insight.proposal.incoming_evidence.quote));
  assert.equal(result.model_called,false);assert.equal(result.canonical_write,false);
});
test("repeated knowledge produces no new insight",async()=>{
  const r=await encounter(root,"repeat-reading");
  assert.equal(r.insight,null);assert.equal(r.truth_verified,false);
  assert.equal(r.persistent_write,false);
});
test("reject arbitrary sources and assistant messages",async()=>{
  for(const id of ["assistant","unknown",{},null])await assert.rejects(encounter(root,id),/Unknown demo source/);
});

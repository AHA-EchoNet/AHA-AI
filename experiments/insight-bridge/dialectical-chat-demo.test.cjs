"use strict";
const test=require("node:test"),assert=require("node:assert/strict");
const {demo}=require("./dialectical-chat-demo.cjs");
const root=process.env.AHA_UPSTREAM_ROOT;
if(!root)throw Error("AHA_UPSTREAM_ROOT required");
test("fixed chat demo uses event lifecycle and source-bound discussion",async()=>{
  const d=await demo(root);
  assert.equal(d.reviewer,"authored_demo");assert.equal(d.model_called,false);
  assert.equal(d.canonical_write,false);assert.equal(d.persistent_write,false);
  assert.equal(d.discussion.request_id,d.proposal.request_id);
  assert.equal(d.discussion.question,d.proposal.open_question);
  assert.equal(d.discussion.trigger_ingest,false);
  assert.equal(d.discussion.prior.evidence.length,2);
  assert.equal(d.discussion.incoming.evidence.length,2);
  assert.deepEqual(await demo(root),d);
});

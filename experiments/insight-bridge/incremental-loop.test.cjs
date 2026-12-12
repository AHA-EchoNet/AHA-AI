"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const {advance}=require("./incremental-loop.cjs");
const {fixture}=require("./cross-domain-fixture.cjs");
const root=process.env.AHA_UPSTREAM_ROOT;
if(!root)throw Error("AHA_UPSTREAM_ROOT required");
test("a new source reveals a candidate, replay does not repeat it",()=>{
  const full=fixture(),initial=structuredClone(full);
  initial.fixture.sources.pop();delete initial.domains["demo-school"];
  const first=advance(root,initial);
  assert.equal(first.new_connections.length,0);
  const second=advance(root,full,first.next_keys);
  assert.equal(second.new_connections.length,1);
  const replay=advance(root,full,second.next_keys);
  assert.equal(replay.new_connections.length,0);
  assert.equal(replay.unchanged_count,1);
  assert.equal(replay.persistent_write,false);
  assert.equal(replay.canonical_write,false);
});
test("removed source invalidates earlier candidate",()=>{
  const full=fixture(),first=advance(root,full);
  full.fixture.sources.pop();delete full.domains["demo-school"];
  const second=advance(root,full,first.next_keys);
  assert.deepEqual(second.invalidated_keys,first.next_keys);
  assert.deepEqual(second.next_keys,[]);
});
test("invalid checkpoint rejected",()=>assert.throws(()=>advance(root,fixture(),["invalid"])));

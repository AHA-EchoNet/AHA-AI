"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const {preview}=require("./cross-domain.cjs");
const {fixture,hash}=require("./cross-domain-fixture.cjs");
const root=process.env.AHA_UPSTREAM_ROOT;
if(!root)throw Error("AHA_UPSTREAM_ROOT required");
test("source-separated cross-domain candidate with exact anchors",()=>{
  const input=fixture(),before=JSON.stringify(input),r=preview(root,input);
  assert.equal(JSON.stringify(input),before);
  assert.equal(r.candidates_evaluated,2);
  assert.equal(r.eligible_with_unique_anchors,2,JSON.stringify(r));
  assert.equal(r.connections.length,1,JSON.stringify(r));
  const c=r.connections[0];
  assert.equal(c.relation,"equivalent");
  assert.notEqual(c.left.domain,c.right.domain);
  assert.notEqual(c.left.source_sha256,c.right.source_sha256);
  assert.equal(c.causal_inference,null);
  assert.equal(c.merge_allowed,false);
  assert.equal(c.independent_corroboration,false);
  for(const side of [c.left,c.right]){
    const s=input.fixture.sources.find(s=>s.id===side.source_id);
    for(const a of side.anchors)assert.equal(s.source_text.slice(a.start_utf16,a.end_utf16),a.quote);
  }
  assert.equal(r.canonical_write,false);
  assert.equal(r.review_required,true);
});
test("domain labels cannot transform duplicated text into corroboration",()=>{
  const input=fixture();
  input.fixture.sources[1]={...structuredClone(input.fixture.sources[0]),id:"demo-school"};
  const r=preview(root,input);
  assert.equal(r.connections.length,0);
  assert.equal(r.excluded.duplicate_source_text,1);
});
test("same domain is not cross-disciplinary",()=>{
  const input=fixture();input.domains["demo-school"]="film";
  const r=preview(root,input);
  assert.equal(r.connections.length,0);
  assert.equal(r.excluded.same_domain,1);
});
test("unrelated source quotes cannot be borrowed across sources",()=>{
  const input=fixture();
  input.fixture.sources[1].candidates[0].evidence[0].quote=input.fixture.sources[0].candidates[0].evidence[0].quote;
  const r=preview(root,input);
  assert.equal(r.eligible_with_unique_anchors,1);
  assert.equal(r.connections.length,0);
});
test("invalid domain metadata fails closed",()=>{
  for(const mutate of [
    x=>delete x.domains["demo-school"],
    x=>x.domains["demo-school"]="private-profile",
    x=>x.domains["demo-other"]="historie"
  ]){const x=fixture();mutate(x);assert.throws(()=>preview(root,x));}
});
test("ambiguous quote location cannot produce a cross-domain connection",()=>{
  const input=fixture(),s=input.fixture.sources[1];
  s.source_text+=" "+s.candidates[0].evidence[0].quote;
  s.source_sha256=hash(s.source_text);
  const r=preview(root,input);
  assert.equal(r.connections.length,0);
  assert.equal(r.eligible_with_unique_anchors,1);
});

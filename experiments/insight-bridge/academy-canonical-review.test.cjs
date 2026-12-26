"use strict";
const test=require("node:test"),assert=require("node:assert/strict");
const fs=require("node:fs"),os=require("node:os"),path=require("node:path"),{createHash}=require("node:crypto");
const {localReview,run}=require("./academy-canonical-review.cjs");
const root=process.env.AHA_CANONICAL_QUALITY_ROOT;
if(!root)throw Error("Pinned upstream required");
const sha=x=>createHash("sha256").update(x).digest("hex");
function fixture(){
 const prior="Fiktiv hypotese: Felles merking av kostymer kan gjøre gjenfinning lettere.";
 const incoming="Fiktiv observasjon: Felles merking av kostymer hjalp bare når brukerne forstod merkene.";
 return {format:"aha-academy-dialectical-handoff-v1",case_id:"1".repeat(64),
  worksheet_sha256:"2".repeat(64),review_sha256:"3".repeat(64),permission_sha256:"4".repeat(64),valid_until:"",
  source:{adapter:"fagverk",repository:"Paradispartiet/History-Go",revision:"a".repeat(40),
   git_blob:"b".repeat(40),path:"data/fagverk/fixture.json"},source_sha256:"5".repeat(64),
  prior:{key:"s:p1",text:prior,sha256:sha(prior),signals:["alternative"]},
  incoming:{key:"s:p2",text:incoming,sha256:sha(incoming),claim_ids:["fixture"]},
  local_review_only:true,recorded_permission:true,training_approved:false,truth_verified:false,canonical_write:false};
}
function decision(h){
 return {relation:"new_condition",reason:"Merkingen krever forståelse.",uncertainty:"Andre betingelser er ikke undersøkt.",
  incoming_quote:h.incoming.text,contribution:"Felles merking kan hjelpe dersom brukerne kjenner merkene.",
  preserved:"Felles merking kan være nyttig.",changed:"Effekten avhenger av forståelse.",
  alternative:"Erfaring med systemet kan forklare forskjellen.",open_question:"Hvilke brukergrupper kjenner merkene?"};
}
test("canonical classifier prepares study material without confirmed insight or fact labels",()=>{
 const result=localReview(root,fixture()).prepare();
 assert.equal(result.prepared.status,"awaiting_explicit_review");
 assert.equal(result.prepared.packets.length,1);
 const p=result.prepared.packets[0];
 assert.equal(p.prior.evidence_kind,"analytical_statement_not_confirmed_insight");
 assert.equal(p.incoming.evidence_kind,"claim_linked_text_not_verified_fact");
 assert.equal(p.incoming.corpus_id,null);
 assert.equal(p.signals.conflict_verified,false);
 assert.equal(result.draft,null);
 assert.equal(result.production_ingest,false);
});
test("canonical reviewer produces a draft only and preserves alternative and uncertainty",()=>{
 const h=fixture(),r=localReview(root,h).prepare(decision(h));
 assert.equal(r.draft.status,"draft_for_human_review");
 assert.equal(r.draft.revision_allowed,false);
 assert.equal(r.draft.source_anchor.quote,h.incoming.text);
 assert.equal(r.draft.canonical_write,false);
 assert.equal(r.draft.truth_verified,false);
 assert.equal(r.training_approved,false);
 assert.equal(r.model_called,false);
});
test("canonical review can suppress and rejects a fabricated source quote",()=>{
 const h=fixture(),api=localReview(root,h),d=decision(h);
 assert.throws(()=>api.prepare({...d,incoming_quote:"Fiktivt sitat som ikke finnes."}),/quote/);
 const suppressed=api.prepare({relation:"insufficient_evidence",reason:d.reason,uncertainty:d.uncertainty,
  incoming_quote:null,contribution:null,preserved:null,changed:null,alternative:null,open_question:null});
 assert.equal(suppressed.draft.status,"suppressed_by_reviewer");
 assert.equal(suppressed.draft.contribution,undefined);
});
test("reject expired permission, false rights, modified paragraph and identical source",()=>{
 for(const change of [h=>h.recorded_permission=false,h=>h.valid_until="2000-01-01",
   h=>h.prior.text+=" changed",h=>h.incoming.key=h.prior.key]){
   const h=fixture();change(h);assert.throws(()=>localReview(root,h));
 }
});
test("private output and bound decision file, no overwrite",()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),"aha-academy-"));
 try{
  const h=fixture(),input=path.join(dir,"handoff.json"),out=path.join(dir,"result.json"),d=path.join(dir,"decision.json");
  const raw=JSON.stringify(h);fs.writeFileSync(input,raw,{mode:0o600});
  fs.writeFileSync(d,JSON.stringify({handoff_file_sha256:"0".repeat(64),decision:decision(h)}),{mode:0o600});
  assert.throws(()=>run(root,input,sha(raw),out,d),/Decision handoff mismatch/);
  assert.throws(()=>run(root,input,"0".repeat(64),out),/Handoff digest mismatch/);
  fs.writeFileSync(d,JSON.stringify({handoff_file_sha256:sha(raw),decision:decision(h)}));
  const r=run(root,input,sha(raw),out,d);
  assert.equal(r.draft_status,"draft_for_human_review");
  assert.equal(r.canonical_write,false);
  assert.equal(fs.statSync(out).mode&0o777,0o600);
  assert.throws(()=>run(root,input,sha(raw),out,d));
 }finally{fs.rmSync(dir,{recursive:true,force:true});}
});

test("actual canonical document binds literal source spans, never a verified claim",()=>{
 const h=fixture();
 const repeated="Den fiktive gruppen registrerte 24 besøk torsdag.";
 h.incoming.text=repeated+" "+repeated+" En annen måling var ikke tilgjengelig.";
 h.incoming.sha256=sha(h.incoming.text);
 const api=localReview(root,h),p=api.prepare().prepared.packets[0];
 const context=p.source_claim_context;
 assert.equal(context.status,"literal_claim_inventory");
 assert.equal(context.semantic_identity_verified,false);
 const claims=context.claims.filter(c=>c.text===repeated);
 assert.equal(claims.length,2);
 for(const c of claims)assert.equal(h.incoming.text.slice(c.start_utf16,c.end_utf16),c.text);
 const d=decision(h);d.incoming_quote=repeated;
 assert.throws(()=>api.prepare(d),/ambiguous source quote/);
 const chosen=claims[1],anchor={claim_id:chosen.id,source_text_hash:context.source_text_hash,start_utf16:chosen.start_utf16,end_utf16:chosen.end_utf16};
 const result=api.prepare({...d,incoming_anchor:anchor});
 assert.equal(result.draft.source_anchor.selection_method,"explicit_literal_span");
 assert.equal(result.draft.source_anchor.start_utf16,chosen.start_utf16);
 assert.equal(result.draft.source_anchor.interpretation_verified,false);
 assert.equal(result.draft.truth_verified,false);
 assert.equal(result.draft.revision_allowed,false);
 for(const wrong of [{...anchor,source_text_hash:"0".repeat(64)},{...anchor,start_utf16:anchor.start_utf16+1},{...anchor,claim_id:"wrong"}])
   assert.throws(()=>api.prepare({...d,incoming_anchor:wrong}),/Invalid or stale source quote anchor/);
});

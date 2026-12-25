"use strict";
// Explicitly local study comparison, no fabricated source events or confirmed memories.
// Delegate review and relation classification to pinned canonical modules.
const fs=require("node:fs"),path=require("node:path"),vm=require("node:vm");
const {createHash}=require("node:crypto");
const {verify,pin}=require("./canonical-quality.cjs");
const sha=x=>createHash("sha256").update(x).digest("hex");
const isSha=x=>typeof x==="string"&&/^[a-f0-9]{64}$/.test(x);
function validate(h){
 const keys=["format","case_id","worksheet_sha256","review_sha256","permission_sha256","valid_until",
  "source","source_sha256","prior","incoming","local_review_only","recorded_permission","training_approved","truth_verified","canonical_write"];
 if(!h||Object.keys(h).sort().join()!==keys.sort().join()||h.format!=="aha-academy-dialectical-handoff-v1"||
    h.local_review_only!==true||h.recorded_permission!==true||h.training_approved!==false||
    h.truth_verified!==false||h.canonical_write!==false||
    !["case_id","worksheet_sha256","review_sha256","permission_sha256","source_sha256"].every(k=>isSha(h[k])))
   throw Error("Invalid review handoff");
 if(typeof h.valid_until!=="string"||(h.valid_until&&(!/^\d{4}-\d{2}-\d{2}$/.test(h.valid_until)||
    !Number.isFinite(Date.parse(h.valid_until))||new Date(h.valid_until).toISOString().slice(0,10)!==h.valid_until||
    h.valid_until<new Date().toISOString().slice(0,10))))throw Error("Expired review permission");
 if(h.source?.repository!=="Paradispartiet/History-Go"||h.source.adapter!=="fagverk"||
    !/^[a-f0-9]{40}$/.test(h.source.revision)||!/^[a-f0-9]{40}$/.test(h.source.git_blob)||
    !/^data\/fagverk\/[a-zA-Z0-9_./-]+\.json$/.test(h.source.path)||h.source.path.split("/").includes(".."))
   throw Error("Unexpected source provenance");
 for(const row of [h.prior,h.incoming]){
   if(typeof row?.key!=="string"||!row.key||typeof row.text!=="string"||!row.text.trim()||
      row.text.length>8000||sha(row.text)!==row.sha256)throw Error("Invalid paragraph binding");
 }
 if(h.prior.key===h.incoming.key||h.prior.sha256===h.incoming.sha256||
    !Array.isArray(h.prior.signals)||!Array.isArray(h.incoming.claim_ids)||!h.incoming.claim_ids.length)
   throw Error("Separate analytical and claim-linked paragraphs required");
}
function localReview(root,h){
 validate(h);
 const base=verify(root),ctx=vm.createContext(Object.create(null),{codeGeneration:{strings:false,wasm:false}});
 ctx.window=ctx;
 for(const name of ["js/ahaInsightRelationClassifierV2.js","js/ahaChatIngestRuntime.js","js/ahaDialecticalReview.js"]){
  const raw=fs.readFileSync(path.join(base,name));
  const blob=createHash("sha1").update("blob "+raw.length+"\0").update(raw).digest("hex");
  if(blob!==pin.files[name])throw Error("Canonical module changed");
  vm.runInContext(raw.toString("utf8"),ctx,{timeout:1000,filename:name});
 }
 // Adapter supplies study material only. It does not impersonate the
 // canonical approved-source bridge, approved corpus or confirmed memory.
 ctx.handoffJSON=JSON.stringify(h);
 return {prepare(decision){
   ctx.decisionJSON=JSON.stringify(decision??null);
   return JSON.parse(vm.runInContext(`(()=>{
     const h=JSON.parse(handoffJSON),decision=JSON.parse(decisionJSON);
     const sourceId="academy:"+h.case_id+":"+h.incoming.key;
     const prior={kind:"academy_analytical_statement",record_id:h.prior.key,
       origin_id:h.case_id,claim:h.prior.text,source_truth_verified:false};
     const incoming={source_event_id:sourceId,corpus_id:null,text:h.incoming.text,source_type:"academy_fagverk_local_review",
       source_truth_verified:false};
     const comparison={prepareCurrent(id){
       if(id!==sourceId)throw Error("Unexpected study source");
       return {status:"material_for_review",comparisons:[{prior}],incoming};
     }};
     const api=AHADialecticalReview.create({comparison});
     const prepared=api.prepare(sourceId,{});
     const draft=decision===null?null:api.review(sourceId,{},prepared.packets[0],decision);
     // Preserve the canonical algorithm, but label academy inputs accurately.
     for(const p of prepared.packets){
       p.prior.evidence_kind="analytical_statement_not_confirmed_insight";
       p.incoming.evidence_kind="claim_linked_text_not_verified_fact";
     }
     return JSON.stringify({format:"aha-academy-canonical-review-preview-v1",
       case_id:h.case_id,review_sha256:h.review_sha256,permission_sha256:h.permission_sha256,
       prior_role:"analytical_statement_not_confirmed_insight",incoming_role:"claim_linked_text_not_verified_fact",
       prepared,draft,production_ingest:false,model_called:false,canonical_write:false,
       training_approved:false,truth_verified:false});
   })()`,ctx,{timeout:2000}));
 }};
}
function readPrivate(p){
 const full=fs.realpathSync(p);
 if(fs.lstatSync(p).isSymbolicLink()||!fs.statSync(full).isFile())throw Error("Regular private file required");
 for(let d=path.dirname(full);;d=path.dirname(d)){
   if(fs.existsSync(path.join(d,".git")))throw Error("Private files must be outside Git");
   if(path.dirname(d)===d)break;
 }
 const raw=fs.readFileSync(full);
 if(raw.length>512000)throw Error("Oversized review input");
 return raw;
}
function writePrivate(p,value){
 const parent=fs.realpathSync(path.dirname(p));
 for(let d=parent;;d=path.dirname(d)){
   if(fs.existsSync(path.join(d,".git")))throw Error("Private output must be outside Git");
   if(path.dirname(d)===d)break;
 }
 fs.writeFileSync(path.join(parent,path.basename(p)),JSON.stringify(value,null,2)+"\n",{flag:"wx",mode:0o600});
}
function run(root,input,expected,out,decisionPath=null){
 const raw=readPrivate(input);
 if(!isSha(expected)||sha(raw)!==expected)throw Error("Handoff digest mismatch");
 const h=JSON.parse(raw),envelope=decisionPath===null?null:JSON.parse(readPrivate(decisionPath));
 if(envelope!==null&&(Object.keys(envelope).sort().join()!=="decision,handoff_file_sha256"||envelope.handoff_file_sha256!==expected))throw Error("Decision handoff mismatch");
 const decision=envelope?.decision??null;
 const result=localReview(root,h).prepare(decision);
 result.handoff_file_sha256=expected;
 result.canonical_revision=pin.commit;
 writePrivate(out,result);
 return {cases:1,status:result.prepared.status,draft_status:result.draft?.status??null,
   canonical_write:false,training_approved:0,model_called:false};
}
module.exports={localReview,run};
if(require.main===module){
 try{
  const [root,input,expected,out,decision,...extra]=process.argv.slice(2);
  if(!root||!input||!expected||!out||extra.length)throw Error("Usage");
  console.log("AHA_ACADEMY_CANONICAL "+JSON.stringify(run(root,input,expected,out,decision??null)));
 }catch(e){console.error("Academy review blocked: "+e.name);process.exitCode=1;}
}

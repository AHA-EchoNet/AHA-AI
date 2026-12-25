"use strict";
// Local synthetic integration of the existing AHA Insight Engine V2.
// No source generation, model calls, storage, or canonical authority.
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const crypto=require("node:crypto");
const REVISION="b9741997b7b3f53ccdd596b8233e15dcf6fa99b0";
const MODULES=[
  ["js/ahaInsightQualityGateV2.js","77eef58bd7d1ce3f8e12e8af861fec627a56bd91"],
  ["js/ahaInsightRelationClassifierV2.js","3adaf9728210ed1e7387c3a5985843124fc5193d"]
];
const sha256=text=>crypto.createHash("sha256").update(text,"utf8").digest("hex");
function blobId(raw){
  return crypto.createHash("sha1").update(Buffer.from("blob "+raw.length+"\0")).update(raw).digest("hex");
}
function exact(obj,keys){
  if(!obj||typeof obj!=="object"||Array.isArray(obj)||
    Object.keys(obj).sort().join("|")!==keys.slice().sort().join("|"))throw Error("Unexpected fields");
}
function text(value,max,min=1){
  if(typeof value!=="string"||value.trim().length<min||value.length>max)throw Error("Invalid text");
}
function load(root){
  const ctx=vm.createContext(Object.create(null),{codeGeneration:{strings:false,wasm:false}});
  for(const [name,digest] of MODULES){
    const raw=fs.readFileSync(path.join(root,name));
    if(blobId(raw)!==digest)throw Error("Pinned upstream blob mismatch: "+name);
    vm.runInContext(raw.toString("utf8"),ctx,{filename:name,timeout:1000});
  }
  if(vm.runInContext("AHAInsightQualityGateV2.GATE_SCHEMA",ctx)!=="aha_insight_quality_gate_v2"||
     vm.runInContext("AHAInsightRelationClassifierV2.RELATION_SCHEMA",ctx)!=="aha_insight_relation_classification_v2")
    throw Error("Upstream API mismatch");
  return ctx;
}
function validate(input){
  exact(input,["format","mode","sources"]);
  if(input.format!=="aha-insight-bridge-input-v1"||input.mode!=="synthetic")throw Error("Synthetic fixtures only");
  if(!Array.isArray(input.sources)||input.sources.length<1||input.sources.length>8)throw Error("Invalid source count");
  const ids=new Set();
  for(const s of input.sources){
    exact(s,["id","source_text","source_sha256","candidates"]);
    if(typeof s.id!=="string"||!/^demo-[a-z0-9-]{1,80}$/.test(s.id)||ids.has(s.id))throw Error("Invalid synthetic source ID");
    ids.add(s.id);text(s.source_text,8000);
    if(sha256(s.source_text)!==s.source_sha256)throw Error("Source checksum mismatch");
    if(!Array.isArray(s.candidates)||s.candidates.length<1||s.candidates.length>4)throw Error("Invalid candidate count");
    for(const c of s.candidates){
      exact(c,["insight","type","abstraction","evidence","why_it_matters","confidence","uncertainty","causal_status"]);
      for(const k of ["insight","abstraction","why_it_matters"])text(c[k],1500);
      text(c.uncertainty,1500,0);
      if(!["principle","mechanism","pattern","tension","consequence","generalization"].includes(c.type)||
        !["high","medium","low"].includes(c.confidence)||
        !["not_causal","source_explicit","interpretive"].includes(c.causal_status))throw Error("Invalid candidate enum");
      if(!Array.isArray(c.evidence)||c.evidence.length<2||c.evidence.length>3)throw Error("Invalid evidence count");
      for(const e of c.evidence){
        exact(e,["quote","role"]);text(e.quote,4000);
        if(!["supports","limits"].includes(e.role))throw Error("Invalid evidence role");
      }
    }
  }
}
function evaluateInternal(root,input,includeSignals){
  validate(input);
  const ctx=load(root);
  // Supply plain JSON in the VM, never host callbacks or filesystem access.
  ctx.inputJSON=JSON.stringify(input);
  const output=vm.runInContext(`(() => {
    const input=JSON.parse(inputJSON);
    const decisions=[],eligible=[];
    for(const s of input.sources){
      s.candidates.forEach((candidate,index)=>{
        const gate=AHAInsightQualityGateV2.evaluateCandidate(candidate,s.source_text,index);
        const exactEvidence=candidate.evidence.every(e=>s.source_text.includes(e.quote));
        const accepted=exactEvidence&&gate.eligible_for_insight_review===true;
        const id=s.id+":"+index;
        decisions.push({id,source_id:s.id,source_sha256:s.source_sha256,
          status:accepted?"candidate_for_human_review":"rejected",
          exact_evidence:exactEvidence,metrics:gate.metrics,blocking_reasons:gate.blocking_reasons});
        if(accepted)eligible.push({id,source_event_id:s.id,source_text_hash:s.source_sha256,
          candidate,gate_decision:gate});
      });
    }
    const relations=AHAInsightRelationClassifierV2.classifySet(eligible);
    if(relations.mode!=="shadow"||Object.values(relations.policy).some(v=>v!==false))
      throw Error("Upstream authority boundary changed");
    return JSON.stringify({decisions,relations:relations.pairs.map(p=>({
      left_id:p.left_id,right_id:p.right_id,relation:p.relation,confidence:p.confidence
    })),signals:relations.pairs.map(p=>({left_id:p.left_id,right_id:p.right_id,
      overlap:p.features.semantic_score,polarity_conflict:p.features.polarity_conflict,
      direction_conflict:p.features.direction_conflict,causal_conflict:p.features.causal_conflict,
      literal_quantity_change:p.features.literal_quantity_change,
      literal_time_change:p.features.literal_time_change,
      literal_scope_change:p.features.literal_scope_change,
      literal_status_change:p.features.literal_status_change,
      literal_changes_are_verified_conflicts:false
    }))});
  })()`,ctx,{timeout:2000});
  const {signals,...result}=JSON.parse(output);
  return {format:"aha-insight-bridge-report-v1",mode:"synthetic",upstream_revision:REVISION,
    ...result,...(includeSignals?{heuristic_signals:signals}:{}),human_review_required:true,canonical_write:false,
    dedupe_write:false,production_gate_authority:false,model_called:false};
}
function evaluate(root,input){return evaluateInternal(root,input,false);}
function evaluateWithSignals(root,input){return evaluateInternal(root,input,true);}
module.exports={evaluate,evaluateWithSignals,blobId,REVISION,MODULES};
if(require.main===module){
  const [root,input]=process.argv.slice(2);
  if(!root||!input)throw Error("Usage: node insight-bridge.cjs UPSTREAM_CHECKOUT SYNTHETIC_FIXTURE.json");
  console.log(JSON.stringify(evaluate(root,JSON.parse(fs.readFileSync(input,"utf8"))),null,2));
}

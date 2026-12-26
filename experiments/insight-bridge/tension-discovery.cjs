"use strict";
// Retrieve possible challenges, not verified contradictions, from the existing
// pinned relation classifier. No extra model, storage, network or inference of truth.
const {evaluateWithSignals}=require("./insight-bridge.cjs");
const {createHash}=require("node:crypto");
const hash=x=>createHash("sha256").update(JSON.stringify(x)).digest("hex");
function exact(o,keys){
  if(!o||typeof o!=="object"||Array.isArray(o)||JSON.stringify(Object.keys(o).sort())!==JSON.stringify(keys.slice().sort()))throw Error("Unexpected fields");
}
function ids(v,allowed,max){
  if(!Array.isArray(v)||!v.length||v.length>max||new Set(v).size!==v.length||v.some(x=>typeof x!=="string"||!allowed.has(x)))throw Error("Invalid selection");
  return new Set(v);
}
function discover(root,input,previous=[]){
  exact(input,["fixture","prior_candidate_ids","incoming_source_ids"]);
  if(!Array.isArray(previous)||previous.length>496||previous.some(k=>typeof k!=="string"||!/^[a-f0-9]{64}$/.test(k)))throw Error("Invalid checkpoint");
  const report=evaluateWithSignals(root,input.fixture);
  const sources=new Map(input.fixture.sources.map(s=>[s.id,s]));
  const decisions=new Map(report.decisions.map(d=>[d.id,d]));
  const eligible=new Set(report.decisions.filter(d=>d.status==="candidate_for_human_review").map(d=>d.id));
  const prior=ids(input.prior_candidate_ids,eligible,32);
  const incoming=ids(input.incoming_source_ids,sources,8);
  if([...prior].some(id=>incoming.has(decisions.get(id).source_id)))throw Error("Prior and incoming sources must be disjoint");
  function describe(id){
    if(!eligible.has(id))return null;
    const decision=decisions.get(id),source=sources.get(decision.source_id);
    const candidate=source.candidates[Number(id.split(":").at(-1))];
    const evidence=[];
    for(const e of candidate.evidence){
      const start=source.source_text.indexOf(e.quote);
      if(start<0||source.source_text.indexOf(e.quote,start+1)>=0)return null;
      evidence.push({quote:e.quote,role:e.role,start_utf16:start,end_utf16:start+e.quote.length,role_verified:false});
    }
    if(!evidence.some(e=>e.role==="supports"))return null;
    return {candidate_id:id,source_id:source.id,source_sha256:source.source_sha256,
      claim:candidate.insight,causal_status:candidate.causal_status,evidence};
  }
  const candidates=[];
  for(const signal of report.heuristic_signals){
    const [left,right]=[signal.left_id,signal.right_id];
    const priorId=prior.has(left)?left:prior.has(right)?right:null;
    if(!priorId)continue;
    const newId=priorId===left?right:left;
    if(!incoming.has(decisions.get(newId).source_id))continue;
    const conflicts=["polarity_conflict","direction_conflict","causal_conflict",
      "literal_quantity_change","literal_time_change","literal_scope_change","literal_status_change"].filter(k=>signal[k]===true);
    // Conservative retrieval threshold, NOT a probability or proof.
    if(!conflicts.length||signal.overlap<0.45)continue;
    const old=describe(priorId),fresh=describe(newId);
    if(!old||!fresh||old.source_sha256===fresh.source_sha256)continue;
    const key=hash([old,fresh,conflicts]);
    candidates.push({key,prior:old,incoming:fresh,signals:conflicts,overlap:signal.overlap,
      status:"possible_tension_for_review",contradiction_verified:false,
      next_action:"compare_scope_evidence_and_alternative_explanations",revision_allowed:false});
  }
  candidates.sort((a,b)=>b.overlap-a.overlap||a.key.localeCompare(b.key));
  const seen=new Set(previous);
  return {format:"aha-tension-discovery-v1",mode:"synthetic",upstream_revision:report.upstream_revision,
    new_challenges:candidates.filter(c=>!seen.has(c.key)),unchanged_count:candidates.filter(c=>seen.has(c.key)).length,
    next_keys:candidates.map(c=>c.key).sort(),review_required:true,
    canonical_write:false,persistent_write:false,model_called:false,
    warning:"Lexical conflict and literal difference flags retrieve candidates only. Compare amounts, time, scope and observation status in the sources; no flag establishes contradiction or agreement."};
}
module.exports={discover};

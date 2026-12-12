"use strict";
// Independent review worksheet for a completed synthetic pilot.
// No provider calls; no score is inferred from author expectations.
const {createHash}=require("node:crypto");
const corpus=require("./dialectical-quality-cases.json");
const hash=x=>createHash("sha256").update(JSON.stringify(x)).digest("hex");
const dimensions=["source_fidelity","novelty","preserves_valid_prior","handles_tension","productive_question"];
const statuses=new Set(["candidate_for_human_review","suppressed_by_supplied_review","not_retrieved","deferred_budget","provider_or_validation_failure"]);
function exact(o,keys){
  if(!o||typeof o!=="object"||Array.isArray(o)||JSON.stringify(Object.keys(o).sort())!==JSON.stringify(keys.slice().sort()))throw Error("Unexpected fields");
}
function validatePilot(p){
  if(p?.format!=="aha-dialectical-provider-pilot-v1"||p.mode!=="synthetic"||p.canonical_write!==false||
     p.persistent_write!==false||p.truth_verified!==false||!Array.isArray(p.rows)||p.rows.length!==corpus.cases.length)throw Error("Invalid synthetic pilot");
  const rows=new Map();
  for(const r of p.rows){
    if(!corpus.cases.some(c=>c.id===r.id)||rows.has(r.id)||!statuses.has(r.status))throw Error("Invalid pilot row");
    if(r.status==="candidate_for_human_review"||r.status==="suppressed_by_supplied_review"){
      if(r.result?.status!==r.status||typeof r.result.reason!=="string"||typeof r.result.uncertainty!=="string")throw Error("Invalid reviewed result");
      if(r.status==="candidate_for_human_review"&&[r.result.contribution,r.result.open_question].some(s=>typeof s!=="string"||!s.trim()))throw Error("Missing contribution");
    }
    rows.set(r.id,r);
  }
  return rows;
}
function worksheet(p){
  const rows=validatePilot(p);
  const packet={format:"aha-dialectical-independent-review-v1",mode:"synthetic",dimensions,
    cases:corpus.cases.map(c=>{
      const r=rows.get(c.id);
      const candidate=r.status==="candidate_for_human_review"?{claim:r.result.contribution,question:r.result.open_question,uncertainty:r.result.uncertainty}:null;
      const options=[candidate,{claim:c.weak_revision,question:null,uncertainty:null},
        c.reference_revision?{claim:c.reference_revision,question:null,uncertainty:null}:null];
      // Stable rotation and opaque option IDs; reference labels remain outside the worksheet.
      const permutation=[0,1,2].sort((a,b)=>hash([c.id,a]).localeCompare(hash([c.id,b])));
      return {id:c.id,prior:c.prior,incoming:c.incoming,
        options:permutation.map((n,i)=>({id:String.fromCharCode(65+i),...{proposal:options[n]}})),
        model_result_available:["candidate_for_human_review","suppressed_by_supplied_review"].includes(r.status)};
    })};
  return {...packet,worksheet_id:hash(packet)};
}
function score(p,review){
  const w=worksheet(p),rows=validatePilot(p);
  exact(review,["worksheet_id","reviewer_id","cases"]);
  if(review.worksheet_id!==w.worksheet_id||typeof review.reviewer_id!=="string"||!review.reviewer_id.trim()||review.reviewer_id.length>100||
     !Array.isArray(review.cases)||review.cases.length!==w.cases.length)throw Error("Invalid or stale independent review");
  const seen=new Set(),details=[];
  for(const r of review.cases){
    exact(r,["id","preferred","worth_inquiry","ratings","reason"]);
    const item=w.cases.find(c=>c.id===r.id);
    if(!item||seen.has(r.id)||!["A","B","C","none"].includes(r.preferred)||typeof r.worth_inquiry!=="boolean"||typeof r.reason!=="string"||!r.reason.trim())throw Error("Invalid case judgment");
    if(r.preferred!=="none"&&!item.options.find(o=>o.id===r.preferred)?.proposal)throw Error("Select none rather than an empty option");
    seen.add(r.id);
    exact(r.ratings,["A","B","C"]);
    for(const opt of item.options){
      const rating=r.ratings[opt.id];
      if(opt.proposal===null){if(rating!==null)throw Error("No proposal must have null ratings");continue;}
      exact(rating,dimensions);
      for(const d of dimensions){
        if(!Number.isInteger(rating[d])||rating[d]<0||rating[d]>2)throw Error("Ratings must be integers 0..2");
      }
    }
    const permutation=[0,1,2].sort((a,b)=>hash([r.id,a]).localeCompare(hash([r.id,b])));
    const modelId=String.fromCharCode(65+permutation.indexOf(0));
    const row=rows.get(r.id),available=item.model_result_available;
    const shown=row.status==="candidate_for_human_review";
    const modelRating=r.ratings[modelId];
    // A zero for fidelity or novelty is never compensated by verbosity or other scores.
    const qualityPass=shown&&r.worth_inquiry&&modelRating.source_fidelity===2&&modelRating.novelty===2&&
      modelRating.preserves_valid_prior>=1&&modelRating.handles_tension>=1&&modelRating.productive_question>=1;
    details.push({id:r.id,available,shown,worth_inquiry:r.worth_inquiry,
      preferred_model:shown&&r.preferred===modelId,quality_pass:qualityPass,
      correct_suppression:available&&!shown&&!r.worth_inquiry,reason:r.reason,
      model_rating:modelRating});
  }
  const available=details.filter(r=>r.available);
  const shown=available.filter(r=>r.shown);
  const ratio=(a,b)=>b?a/b:null;
  return {format:"aha-dialectical-independent-review-score-v1",worksheet_id:w.worksheet_id,
    cases:details,total:details.length,reviewable:available.length,shown:shown.length,
    coverage:ratio(available.length,details.length),
    quality_pass_rate:ratio(shown.filter(r=>r.quality_pass).length,shown.length),
    preferred_model_rate:ratio(shown.filter(r=>r.preferred_model).length,shown.length),
    incorrect_suppression:available.filter(r=>!r.shown&&r.worth_inquiry).length,
    useful_cases_missed_before_review:details.filter(r=>!r.available&&r.worth_inquiry).length,
    reviewer_identity_verified:false,independent_quality_verified:false,canonical_write:false};
}
module.exports={worksheet,score,dimensions};

"use strict";
// Cross-disciplinary preview using the existing upstream V2 decisions.
const {evaluate,REVISION}=require("./insight-bridge.cjs");
const DOMAINS=Object.freeze(["film","historie","pedagogikk","psykologi","samfunn","sprak","naturvitenskap","matkultur"]);
function preview(root,input){
  if(!input||Object.keys(input).sort().join(",")!=="domains,fixture"||
     !input.domains||Array.isArray(input.domains)||typeof input.domains!=="object")
    throw Error("Explicit domain labels required");
  const report=evaluate(root,input.fixture);
  const sources=input.fixture.sources;
  if(Object.keys(input.domains).length!==sources.length||
     sources.some(s=>!Object.hasOwn(input.domains,s.id)||!DOMAINS.includes(input.domains[s.id])))
    throw Error("Exactly one supported domain per source required");
  const byId=new Map();
  const decisionById=new Map(report.decisions.map(d=>[d.id,d]));
  for(const s of sources){
    for(const [index,candidate] of s.candidates.entries()){
      const id=s.id+":"+index,decision=decisionById.get(id);
      if(decision?.status!=="candidate_for_human_review")continue;
      const anchors=[];
      for(const e of candidate.evidence){
        const start=s.source_text.indexOf(e.quote);
        if(start<0||s.source_text.indexOf(e.quote,start+1)>=0)break;
        anchors.push({quote:e.quote,role:e.role,start_utf16:start,end_utf16:start+e.quote.length});
      }
      // Ambiguous quote positions are not admissible for a cross-source preview.
      if(anchors.length!==candidate.evidence.length)continue;
      byId.set(id,{id,source_id:s.id,domain:input.domains[s.id],source_sha256:s.source_sha256,
        insight:candidate.insight,type:candidate.type,causal_status:candidate.causal_status,
        uncertainty:candidate.uncertainty,anchors});
    }
  }
  const connections=[],excluded={same_domain:0,duplicate_source_text:0,distinct_or_uncertain:0,unresolved_anchor:0};
  for(const r of report.relations){
    const left=byId.get(r.left_id),right=byId.get(r.right_id);
    if(!left||!right){excluded.unresolved_anchor++;continue;}
    if(left.domain===right.domain){excluded.same_domain++;continue;}
    if(left.source_sha256===right.source_sha256){excluded.duplicate_source_text++;continue;}
    if(!["equivalent","resonant"].includes(r.relation)){excluded.distinct_or_uncertain++;continue;}
    connections.push({left,right,relation:r.relation,heuristic_score:r.confidence,
      status:"cross_domain_candidate_for_human_review",
      interpretation:r.relation==="equivalent"?"possible_shared_principle":"possible_thematic_resonance",
      causal_inference:null,independent_corroboration:false,merge_allowed:false});
  }
  connections.sort((a,b)=>(a.left.id+"|"+a.right.id).localeCompare(b.left.id+"|"+b.right.id));
  return {format:"aha-cross-domain-preview-v1",mode:"synthetic",upstream_revision:REVISION,
    sources:sources.length,domains:[...new Set(Object.values(input.domains))].sort(),
    candidates_evaluated:report.decisions.length,eligible_with_unique_anchors:byId.size,
    connections,excluded,review_required:true,canonical_write:false,model_called:false,
    warning:"Domain labels are supplied metadata. Similarity is not evidence of causation, truth or independent corroboration."};
}
module.exports={preview,DOMAINS};
if(require.main===module){
  const [root,file]=process.argv.slice(2);
  if(!root||!file)throw Error("Usage: node cross-domain.cjs UPSTREAM_CHECKOUT FIXTURE.json");
  console.log(JSON.stringify(preview(root,JSON.parse(require("node:fs").readFileSync(file,"utf8"))),null,2));
}

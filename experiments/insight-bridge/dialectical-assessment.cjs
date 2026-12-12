"use strict";
// Conditional proposition comparison, not natural-language understanding.
// Annotations are supplied by a reviewer/provider and remain unverified.
const {evaluate}=require("./insight-bridge.cjs");
const {createHash}=require("node:crypto");
const hash=x=>createHash("sha256").update(JSON.stringify(x)).digest("hex");
const ID=/^[a-z][a-z0-9-]{0,79}$/;
function exact(o,keys){
  if(!o||typeof o!=="object"||Array.isArray(o)||JSON.stringify(Object.keys(o).sort())!==JSON.stringify(keys.slice().sort()))throw Error("Unexpected fields");
}
function identifier(s){if(typeof s!=="string"||!ID.test(s))throw Error("Invalid semantic identifier");return s;}
function annotation(a){
  exact(a,["claim","subject","predicate","context","conditions","quantifier","polarity"]);
  if(typeof a.claim!=="string"||!a.claim.trim()||a.claim.length>1500)throw Error("Invalid claim");
  for(const k of ["subject","predicate","context"])identifier(a[k]);
  if(!Array.isArray(a.conditions)||a.conditions.length>12||new Set(a.conditions).size!==a.conditions.length)throw Error("Invalid conditions");
  a.conditions.forEach(identifier);
  if(!["all","some","unspecified"].includes(a.quantifier)||typeof a.polarity!=="boolean")throw Error("Invalid quantifier or polarity");
  return {...a,conditions:[...a.conditions].sort()};
}
function covers(a,b){return a.conditions.every(c=>b.conditions.includes(c));}
function compare(left,right){
  const a=annotation(left),b=annotation(right);
  let relation,question;
  if(a.subject!==b.subject||a.predicate!==b.predicate){
    relation="different_propositions";question="Are these actually about the same property of the same subject?";
  }else if(a.context!==b.context){
    relation="context_difference";question="What differs between the contexts, and can the principle transfer?";
  }else if(a.polarity===b.polarity){
    relation="compatible_polarity";question="Does the new claim add a condition, mechanism or genuinely new understanding?";
  }else if(a.quantifier==="unspecified"||b.quantifier==="unspecified"){
    relation="unresolved_quantifier";question="Is either claim universal, existential or limited to an example?";
  }else if((a.quantifier==="all"&&covers(a,b))||(b.quantifier==="all"&&covers(b,a))){
    relation="conditional_conflict";question="Does the counterexample actually fall inside the universal claim's scope? What survives if the claim is narrowed?";
  }else if(a.quantifier==="some"&&b.quantifier==="some"){
    relation="compatible_exceptions";question="Under what conditions do the two outcomes occur?";
  }else{
    relation="unresolved_scope";question="Can the scopes overlap, or does a narrower claim leave room for the other?";
  }
  return {relation,question,annotations_verified:false,contradiction_verified:false,
    assumptions:["Canonical subject, predicate and context IDs are correctly assigned.",
      "Conditions are conjunctive and scope containment is meaningful.",
      "The quantified scope is nonempty and both propositions retain their stated polarity."],
    revision_allowed:false};
}
function assess(root,input){
  exact(input,["fixture","prior_candidate_id","incoming_candidate_id","prior","incoming"]);
  const report=evaluate(root,input.fixture);
  const sources=new Map(input.fixture.sources.map(s=>[s.id,s]));
  function bind(id,a){
    const d=report.decisions.find(d=>d.id===id&&d.status==="candidate_for_human_review");
    if(!d)throw Error("Candidate not eligible");
    const s=sources.get(d.source_id),c=s.candidates[Number(id.split(":").at(-1))];
    const normalized=annotation(a);
    if(c.insight!==normalized.claim)throw Error("Annotation not bound to exact candidate claim");
    const evidence=c.evidence.map(e=>{
      const start=s.source_text.indexOf(e.quote);
      if(start<0||s.source_text.indexOf(e.quote,start+1)>=0)throw Error("Ambiguous evidence");
      return {quote:e.quote,role:e.role,start_utf16:start,end_utf16:start+e.quote.length,role_verified:false};
    });
    if(!evidence.some(e=>e.role==="supports"))throw Error("Supporting evidence required");
    return {candidate_id:id,source_id:s.id,source_sha256:s.source_sha256,annotation:normalized,evidence};
  }
  const prior=bind(input.prior_candidate_id,input.prior),incoming=bind(input.incoming_candidate_id,input.incoming);
  if(prior.source_id===incoming.source_id||prior.source_sha256===incoming.source_sha256)throw Error("Distinct sources required");
  const assessment=compare(prior.annotation,incoming.annotation);
  const record={format:"aha-dialectical-assessment-v1",mode:"synthetic",upstream_revision:report.upstream_revision,
    prior,incoming,assessment,review_required:true,model_called:false,truth_verified:false,canonical_write:false,persistent_write:false};
  return {...record,assessment_id:hash(record)};
}
module.exports={compare,assess};

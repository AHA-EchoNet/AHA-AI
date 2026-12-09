"use strict";
// Bridge assessed propositions to the existing revision history.
// No automatic truth judgment, external model, storage or user data.
const {assess}=require("./dialectical-assessment.cjs");
const {develop}=require("./dialectical-history.cjs");
const {createHash}=require("node:crypto");
const hash=x=>createHash("sha256").update(JSON.stringify(x)).digest("hex");
const norm=s=>s.normalize("NFC").toLowerCase().trim().replace(/\s+/g," ");
function exact(o,keys){
  if(!o||typeof o!=="object"||Array.isArray(o)||JSON.stringify(Object.keys(o).sort())!==JSON.stringify(keys.slice().sort()))throw Error("Unexpected fields");
}
function text(s){
  if(typeof s!=="string"||!s.trim()||s.length>1500)throw Error("Invalid proposal text");
  return s.trim();
}
const questions={
  conditional_conflict:"Hvilken del av den tidligere innsikten utfordres av moteksemplet, og hvilken del kan fortsatt holde?",
  context_difference:"Hvilke forskjeller mellom situasjonene kan forklare ulike utfall, og når kan prinsippet overfores?",
  compatible_exceptions:"Hvilke betingelser skiller tilfellene med ulike utfall?",
  unresolved_scope:"Gjelder paastandene samme omraade, og hvilke betingelser maa undersokes?",
  unresolved_quantifier:"Er dette et universelt prinsipp, en mulighet eller en observasjon?",
  compatible_polarity:"Tilfoerer den nye kilden en begrensning, mekanisme eller et genuint nytt spoersmaal?"
};
function prepare(root,input){
  const assessment=assess(root,input);
  const relation=assessment.assessment.relation;
  const suppressed=relation==="different_propositions";
  const packet={format:"aha-dialectical-inquiry-v1",mode:"synthetic",assessment,
    status:suppressed?"no_inquiry":"inquiry_for_review",
    question:suppressed?null:questions[relation],
    next_action:suppressed?"none":"examine_sources_and_propose_revision_or_no_change",
    review_required:true,truth_verified:false,canonical_write:false,persistent_write:false,model_called:false};
  return {...packet,inquiry_id:hash(packet)};
}
function propose(root,input,proposal){
  const inquiry=prepare(root,input);
  exact(proposal,["inquiry_id","outcome","prior_evidence_index","incoming_evidence_index","tension","alternative","claim","preserved","changed","open_question","uncertainty"]);
  if(proposal.inquiry_id!==inquiry.inquiry_id)throw Error("Stale or mismatched inquiry");
  if(inquiry.status==="no_inquiry")throw Error("Unrelated propositions cannot enter revision history");
  const {assessment}=inquiry;
  const {prior,incoming}=assessment;
  const relation=assessment.assessment.relation;
  if(!["retain","revise","unresolved","withdraw"].includes(proposal.outcome))throw Error("Invalid outcome");
  if(proposal.outcome==="withdraw"&&relation!=="conditional_conflict")throw Error("Withdrawal requires a conditional conflict in this prototype");
  if(proposal.outcome==="revise"&&["unresolved_scope","unresolved_quantifier"].includes(relation))throw Error("Resolve the scope before proposing a changed claim");
  function select(side,index){
    if(!Number.isInteger(index)||!side.evidence[index])throw Error("Invalid evidence selection");
    return side.evidence[index];
  }
  const old=select(prior,proposal.prior_evidence_index),fresh=select(incoming,proposal.incoming_evidence_index);
  if(old.role!=="supports"||fresh.role!=="supports")throw Error("Select supporting evidence on both sides");
  const fields={};
  for(const k of ["tension","alternative","preserved","changed","open_question","uncertainty"])fields[k]=text(proposal[k]);
  if(norm(fields.tension)===norm(fields.alternative))throw Error("Alternative must differ from tension");
  if(proposal.outcome==="revise"&&norm(fields.preserved)===norm(fields.changed))throw Error("State what is preserved and what changes separately");
  const {uncertainty,...turnFields}=fields;
  const history=develop(root,{fixture:input.fixture,initial_candidate_id:input.prior_candidate_id,turns:[{
    source_id:incoming.source_id,quote:fresh.quote,outcome:proposal.outcome,claim:proposal.claim,...turnFields
  }]});
  const record={format:"aha-dialectical-revision-preview-v1",mode:"synthetic",inquiry_id:inquiry.inquiry_id,
    assessment_id:assessment.assessment_id,relation,prior_evidence:old,incoming_evidence:fresh,
    history,uncertainty,review_required:true,semantic_value_verified:false,truth_verified:false,
    canonical_write:false,persistent_write:false,model_called:false};
  return {...record,proposal_id:hash(record)};
}
module.exports={prepare,propose};

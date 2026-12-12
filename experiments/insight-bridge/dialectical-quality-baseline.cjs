"use strict";
// Measure the pinned retrieval baseline, without pretending that author labels
// are independent ground truth or that retrieval equals intellectual value.
const {evaluateWithSignals}=require("./insight-bridge.cjs");
const {discover}=require("./tension-discovery.cjs");
const {createHash}=require("node:crypto");
const corpus=require("./dialectical-quality-cases.json");
const hash=s=>createHash("sha256").update(s,"utf8").digest("hex");
function source(id,side){
  const source_text=side.sentences.join(" ");
  return {id,source_text,source_sha256:hash(source_text),candidates:[{
    insight:side.claim,type:"pattern",abstraction:"Sammenholder de to opplysningene i kilden for å avgrense hva observasjonen gjelder.",
    evidence:side.sentences.map(quote=>({quote,role:"supports"})),
    why_it_matters:"Det er relevant å undersøke om observasjonen gjelder også under andre betingelser.",
    confidence:"medium",uncertainty:"Oppdiktet observasjon, ikke bevis for en generell årsak.",causal_status:"not_causal"
  }]};
}
function makeFixture(c){
  return {format:"aha-insight-bridge-input-v1",mode:"synthetic",
    sources:[source("demo-prior",c.prior),source("demo-incoming",c.incoming)]};
}
function measure(root){
  const rows=corpus.cases.map(c=>{
    const fixture=makeFixture(c);
    const r=evaluateWithSignals(root,fixture);
    const eligible=r.decisions.every(d=>d.status==="candidate_for_human_review");
    const found=eligible&&discover(root,{fixture,prior_candidate_ids:["demo-prior:0"],incoming_source_ids:["demo-incoming"]}).new_challenges.length>0;
    return {id:c.id,domain:c.domain,kind:c.kind,expected:c.worth_review,found,eligible,
      result:found?(c.worth_review?"TP":"FP"):(c.worth_review?"FN":"TN"),
      gate_rejections:r.decisions.filter(d=>d.status==="rejected").map(d=>({id:d.id,reasons:d.blocking_reasons})),
      signals:r.heuristic_signals};
  });
  const counts=Object.fromEntries(["TP","FP","FN","TN"].map(k=>[k,rows.filter(r=>r.result===k).length]));
  const ratio=(a,b)=>b?a/b:null;
  return {format:"aha-dialectical-quality-baseline-v1",mode:"synthetic",labels:corpus.labels,rows,counts,
    eligible_pairs:rows.filter(r=>r.eligible).length,total:rows.length,
    retrieval_precision:ratio(counts.TP,counts.TP+counts.FP),retrieval_recall:ratio(counts.TP,counts.TP+counts.FN),
    negative_suppression:ratio(counts.TN,counts.TN+counts.FP),
    intellectual_quality_measured:false,model_called:false,canonical_write:false};
}
function reviewPackets(){
  // Present the material without reference/weak labels or expected outcomes.
  return corpus.cases.map(c=>{
    const choices=[c.reference_revision,c.weak_revision];
    if(hash(c.id).charCodeAt(0)%2)choices.reverse();
    return {id:c.id,domain:c.domain,prior:c.prior,incoming:c.incoming,
      choices:choices.map((claim,i)=>({id:String.fromCharCode(65+i),claim})),
      dimensions:["source_fidelity","genuine_novelty","preserves_valid_prior","handles_tension","opens_productive_question"],
      review_required:true};
  });
}
module.exports={measure,reviewPackets,makeFixture};
if(require.main===module){
  const [root]=process.argv.slice(2);
  if(!root)throw Error("Provide pinned upstream checkout");
  console.log(JSON.stringify(measure(root),null,2));
}

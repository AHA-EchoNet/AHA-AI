"use strict";
const {demo}=require("./dialectical-chat-demo.cjs");
const {develop}=require("./dialectical-history.cjs");
const {makeFixture}=require("./dialectical-quality-baseline.cjs");
const corpus=require("./dialectical-quality-cases.json");
const norm=s=>s.normalize("NFC").trim().toLowerCase().replace(/\s+/g," ");
function field(s){
  if(typeof s!=="string"||!s.trim()||s.length>1200)throw Error("Invalid reflection text");
  return s.trim();
}
async function reflect(root,input){
  if(!input||typeof input!=="object"||Array.isArray(input)||
    JSON.stringify(Object.keys(input).sort())!==JSON.stringify(["alternative","changed","claim","open_question","outcome","preserved","request_id"]))throw Error("Unexpected reflection fields");
  const d=await demo(root),x=d.discussion;
  if(input.request_id!==d.proposal.request_id)throw Error("Stale insight");
  if(!["retain","revise","unresolved"].includes(input.outcome))throw Error("Invalid outcome");
  const {outcome}=input,claim=outcome==="revise"?field(input.claim):x.prior.claim;
  if(outcome!=="revise"&&input.claim!==null)throw Error("Unchanged outcome must not supply a new claim");
  const alternative=field(input.alternative),preserved=field(input.preserved),changed=field(input.changed),open_question=field(input.open_question);
  if(norm(alternative)===norm(d.proposal.reason))throw Error("Provide a distinct alternative");
  if(outcome==="revise"&&norm(preserved)===norm(changed))throw Error("Separate preservation and change");
  const fixture=makeFixture(corpus.cases.find(c=>c.id==="film-scope"));
  const history=develop(root,{fixture,initial_candidate_id:"demo-prior:0",turns:[{
    source_id:x.incoming.source_id,quote:x.proposal.incoming_evidence.quote,
    tension:x.proposal.reason,alternative,outcome,claim,preserved,changed,open_question
  }]});
  return {format:"aha-dialectical-chat-reflection-v1",mode:"synthetic",request_id:input.request_id,
    history,author:"user_draft",review_required:true,semantic_value_verified:false,truth_verified:false,
    model_called:false,canonical_write:false,persistent_write:false,trigger_ingest:false};
}
module.exports={reflect};
if(require.main===module){
  const fs=require("node:fs");
  (async()=>{
    if(process.argv.length!==3)throw Error("Expected upstream");
    const raw=fs.readFileSync(0,"utf8");
    if(raw.length>16384)throw Error("Input too long");
    console.log(JSON.stringify(await reflect(process.argv[2],JSON.parse(raw))));
  })().catch(()=>{process.exitCode=1;});
}

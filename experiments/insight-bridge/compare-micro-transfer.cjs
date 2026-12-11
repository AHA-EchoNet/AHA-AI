"use strict";
// Compare fixed paired checkpoints. This is diagnostic accounting, not a semantic gate.
const fs=require("node:fs"),path=require("node:path");
const {auditDirectory,hash}=require("./micro-synthesis-audit.cjs");
const ARMS=["demo","mixed"],PHASES=["before","after"];
function summarize(pretraining,arms){
  if(pretraining.mode!=="demo"||pretraining.shared_tokenizer!==true||
    pretraining.equal_optimizer_steps!==true||!Array.isArray(pretraining.arms)||pretraining.arms.length!==2||
    !ARMS.every(a=>pretraining.arms.filter(r=>r.arm===a).length===1))throw Error("Paired pretraining report required");
  const base=pretraining.arms.find(r=>r.arm==="demo"),mixed=pretraining.arms.find(r=>r.arm==="mixed");
  for(const k of ["steps","seed","batch_size","parameters"])if(!Number.isInteger(base[k])||base[k]<=0||base[k]!==mixed[k])throw Error("Unequal comparison settings");
  const results=[];
  let trainingHash=null,caseIds=null,tokenizerHash=null;
  for(const arm of ARMS){
    const p=pretraining.arms.find(r=>r.arm===arm),a=arms[arm],t=a?.training;
    if(!t||t.mode!=="synthetic"||t.base_sha256!==p.checkpoint_sha256||t.steps!==300||
       t.seed!==42||t.training_cases!==12||t.external_model_calls!==0||t.canonical_write!==false||
       !/^[0-9a-f]{64}$/.test(t.training_sha256)||!/^[0-9a-f]{64}$/.test(t.trained_sha256))
      throw Error("Training/checkpoint mismatch");
    if(trainingHash!==null&&trainingHash!==t.training_sha256)throw Error("Different synthesis training data");
    trainingHash=t.training_sha256;
    const phases={};
    for(const phase of PHASES){
      const {audit,receipt}=a[phase]??{};
      const expected=phase==="before"?p.checkpoint_sha256:t.trained_sha256;
      if(!audit||audit.mode!=="synthetic"||audit.attempted!==4||audit.runtime_errors!==0||
         audit.legacy_order_only!==0||audit.canonical_write!==false||
         audit.semantic_value_verified!==false||audit.independent_quality_verified!==false||
         receipt?.checkpoint_sha256!==expected||!/^[0-9a-f]{64}$/.test(receipt?.tokenizer_sha256)||
         receipt.external_model_calls!==0||receipt.mode!=="synthetic")throw Error("Unverified comparison cell");
      if(tokenizerHash!==null&&tokenizerHash!==receipt.tokenizer_sha256)throw Error("Different tokenizer");
      tokenizerHash=receipt.tokenizer_sha256;
      const ids=audit.rows.map(r=>r.id+":"+r.input_sha256).join("|");
      if(caseIds!==null&&ids!==caseIds)throw Error("Different benchmark cases");
      caseIds=ids;
      phases[phase]={attempted:4,completed:audit.completed,parsed:audit.parsed_objects,valid:audit.canonical_valid,
        unique_quotes:audit.unique_quotes,training_match_flags:audit.training_match_flags};
    }
    const tokens=Object.values(p.supervised_tokens);
    if(!tokens.length||tokens.some(n=>!Number.isInteger(n)||n<=0))throw Error("Invalid token exposure");
    results.push({arm,pretraining_tokens:tokens.reduce((n,v)=>n+v,0),phases,
      canonical_valid_delta:phases.after.valid-phases.before.valid});
  }
  return {format:"aha-micro-transfer-comparison-v1",mode:"synthetic",results,
    after_mixed_minus_demo:results[1].phases.after.valid-results[0].phases.after.valid,
    equal_pretraining_token_budget:results[0].pretraining_tokens===results[1].pretraining_tokens,
    independent_quality_verified:false,semantic_synthesis_verified:false,canonical_write:false,external_model_calls:0};
}
function compare(root,pretrain,dir){
  const read=p=>{const b=fs.readFileSync(p);if(b.length>512000)throw Error("Oversized artifact");return JSON.parse(b);};
  const arms={};
  for(const arm of ARMS){
    const base=path.join(dir,arm);
    arms[arm]={training:read(path.join(base,"trained","training-report.json"))};
    for(const phase of PHASES){
      const cell=path.join(base,phase);
      arms[arm][phase]={audit:auditDirectory(root,cell),receipt:read(path.join(cell,"receipt.json"))};
    }
  }
  return summarize(read(pretrain),arms);
}
if(require.main===module){
  try{
    const [root,pretrain,dir,out,...rest]=process.argv.slice(2);
    if(!root||!pretrain||!dir||!out||rest.length)throw Error("Usage: compare-micro-transfer.cjs UPSTREAM PRETRAIN_REPORT RESULTS NEW_OUTPUT");
    const report=compare(root,pretrain,dir);
    fs.writeFileSync(out,JSON.stringify(report,null,2)+"\n",{flag:"wx",mode:0o600});
    console.log("MICRO_LANGUAGE_TRANSFER "+JSON.stringify(report));
  }catch(e){console.error(e.message);process.exitCode=1;}
}
module.exports={summarize};

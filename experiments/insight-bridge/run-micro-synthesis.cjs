"use strict";
const {openCanonicalQuality}=require("./canonical-quality.cjs");
const fs=require("node:fs"),path=require("node:path"),{spawnSync}=require("node:child_process");
async function main(){
  const [root,checkpoint,tokenizer,out,flag,...rest]=process.argv.slice(2);
  if(!root||!checkpoint||!tokenizer||!out||flag!=="--allow-local-synthetic"||rest.length)throw Error("Explicit local synthetic opt-in required");
  const api=await openCanonicalQuality(root);
  const fixture=path.join(root,"server/fixtures/aha-dialectical-quality-v1.json");
  const script=path.resolve(__dirname,"../micro-1.0/dialectical_synthesis.py");
  fs.mkdirSync(out,{mode:0o700});
  const diagnostics=[];
  const client={responses:{create:async request=>{
    const result=spawnSync("python",[script,"infer",checkpoint,tokenizer,fixture],{input:request.input[1].content,encoding:"utf8",timeout:180000,maxBuffer:131072});
    if(result.status!==0||result.error){diagnostics.push({status:"runtime_error"});throw Error("Local inference failed");}
    const value=JSON.parse(result.stdout);
    if(!["completed","incomplete"].includes(value.status)||typeof value.output_text!=="string"||value.output_text.length>16000)throw Error("Invalid local response");
    diagnostics.push(value);
    return {status:value.status,output_text:value.output_text};
  }}};
  const report=await api.runLocal({client,model:"AHA-Micro-synthesis-experimental",maxCalls:4,allowLocalSynthetic:true});
  fs.writeFileSync(path.join(out,"report.json"),JSON.stringify(report,null,2),{flag:"wx"});
  fs.writeFileSync(path.join(out,"diagnostics.json"),JSON.stringify(diagnostics,null,2),{flag:"wx"});
  fs.writeFileSync(path.join(out,"worksheet.json"),JSON.stringify(api.worksheet(report),null,2),{flag:"wx"});
  console.log("MICRO_SYNTHESIS_RESULT "+JSON.stringify({attempted:report.model_requests_attempted,structurally_valid:report.structurally_valid,agreement:report.author_label_agreement,invalid:report.invalid_or_failed,external_model_calls:0}));
  if(diagnostics.length!==4||diagnostics.some(d=>d.status==="runtime_error"))process.exitCode=1;
}
main().catch(e=>{console.error(e.message);process.exitCode=1;});

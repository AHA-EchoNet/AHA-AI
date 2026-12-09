"use strict";
// Explicit command-line entry point. No paid request unless explicitly selected.
// Requires the caller's installed OpenAI SDK and environment credentials.
const fs=require("node:fs");
const {runPilot}=require("./dialectical-provider-pilot.cjs");
const {worksheet,score}=require("./dialectical-independent-review.cjs");
async function main(argv,{env=process.env,loadClient=()=>require("openai"),write=s=>process.stdout.write(s)}={}){
  const [mode,...args]=argv;
  if(mode==="worksheet"&&args.length===1){
    write(JSON.stringify(worksheet(JSON.parse(fs.readFileSync(args[0],"utf8"))),null,2)+"\n");return;
  }
  if(mode==="score"&&args.length===2){
    write(JSON.stringify(score(...args.map(p=>JSON.parse(fs.readFileSync(p,"utf8")))),null,2)+"\n");return;
  }
  if(mode!=="pilot"||args.length!==4||args[3]!=="--allow-paid-synthetic")throw Error("Usage: pilot UPSTREAM MODEL MAX_CALLS --allow-paid-synthetic | worksheet PILOT_JSON | score PILOT_JSON REVIEW_JSON");
  const [root,model,budget]=args;
  if(!/^(?:[1-9]|1[0-2])$/.test(budget)||!model.trim()||model.length>100)throw Error("Explicit model and budget 1..12 required");
  if(!env.OPENAI_API_KEY?.trim())throw Error("OPENAI_API_KEY is required");
  const SDK=loadClient();
  const OpenAI=SDK.OpenAI||SDK.default||SDK;
  const client=new OpenAI({apiKey:env.OPENAI_API_KEY,maxRetries:0,timeout:60000});
  const result=await runPilot(root,{client,model,maxCalls:Number(budget),allowPaidSynthetic:true});
  write(JSON.stringify(result,null,2)+"\n");
}
if(require.main===module)main(process.argv.slice(2)).catch(()=>{console.error("Dialectical pilot failed. Check explicit command, local SDK, key, and pinned checkout.");process.exitCode=1;});
module.exports={main};

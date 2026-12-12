"use strict";
// Offline replay of final model answers, never a model execution or semantic verdict.
const fs=require("node:fs"),path=require("node:path"),{pathToFileURL}=require("node:url");
const {createHash}=require("node:crypto"),{isDeepStrictEqual}=require("node:util");
const {verify,pin}=require("./canonical-quality.cjs");
const REVISION="70d244cc86ccca08cf5af4e1e306ecf908b1ad5e",MODEL="Qwen3-1.7B:thinking";
const DIMENSIONS=["source_fidelity","novelty","preservation","alternative_explanation","productive_question","calibrated_uncertainty"];
const sha=x=>createHash("sha256").update(JSON.stringify(x)).digest("hex");
function read(p){const bytes=fs.readFileSync(p);if(bytes.length>512000)throw Error("Oversized synthetic artifact");return JSON.parse(bytes);}
async function prepare(root,report,diagnostics,assembled=null){
 const base=verify(root),staged=report?.instruction_variant==="staged-norwegian-v1";
 if(report?.format!=="aha-dialectical-sequence-report-v1"||report.mode!=="synthetic"||
    report.sequence_id!=="costumes"||report.model!==MODEL||report.model_revision!==REVISION||
    report.prompt_mode!=="thinking"||report.external_model_calls!==0||report.runtime_failures!==0||
    !["baseline","critical-norwegian-v1","staged-norwegian-v1"].includes(report.instruction_variant??"baseline")||
    report.request_budget!==3||!["lexical","lineage_anchor"].includes(report.retrieval_mode)||
    !Array.isArray(report.rows)||report.rows.length!==3||!Array.isArray(diagnostics)||
    (staged?(report.physical_model_call_budget!==6||report.physical_model_calls!==diagnostics.length||
      diagnostics.length>6||!Array.isArray(assembled)||assembled.length!==report.model_requests_attempted):
      (assembled!==null||diagnostics.length!==report.model_requests_attempted||diagnostics.length>3)))
   throw Error("Expected current-version fixed synthetic sequence artifacts");
 const attempted=report.rows.filter(r=>r.model_request_attempted===true);
 if(attempted.length!==(staged?assembled.length:diagnostics.length))throw Error("Attempt count mismatch");
 for(let i=0;i<diagnostics.length;i++){
   const d=diagnostics[i];
   if(!d||d.call!==i+1||d.revision!==REVISION||d.mode!=="thinking"||
      !["completed","incomplete"].includes(d.status)||typeof d.output_text!=="string"||
      d.output_text.length>16000||d.parameters!==1720574976||
      (staged&&(!Number.isInteger(d.encounter)||d.encounter<1||d.encounter>attempted.length||!["decision","contribution"].includes(d.stage)))||
      !Number.isInteger(d.generated_tokens)||d.generated_tokens<0||d.generated_tokens>(staged&&d.stage==="decision"?1024:1536)||
      !Number.isInteger(d.thinking_tokens)||d.thinking_tokens<0||
      !Number.isInteger(d.answer_tokens)||d.answer_tokens<0||d.thinking_tokens+d.answer_tokens>d.generated_tokens||
      !Number.isInteger(d.prompt_tokens)||d.prompt_tokens<1||d.prompt_tokens>4096||
      !Number.isFinite(d.generation_seconds)||d.generation_seconds<0)throw Error("Invalid runtime receipt");
 }
 const canonical=await import(pathToFileURL(path.join(base,"server/ahaDialecticalModelPilotV1.js")).href);
 const protocol=staged?await import(pathToFileURL(path.join(base,"experiments/dialectical-qwen3-reference/staged-sequence.mjs")).href):null;
 let index=0,stageIndex=0,mismatch=false;
 const client={responses:{create:async request=>{
   const expected=attempted[index],encounter=++index,raw=staged?assembled[encounter-1]:diagnostics[encounter-1];
   if(!expected||!raw||request.store!==false||!isDeepStrictEqual(JSON.parse(request.input[1].content),
     {previous_statement:expected.previous_statement,new_source:expected.new_source})){
     mismatch=true;throw Error("Replay request mismatch");
   }
   if(!staged)return {status:raw.status,output_text:raw.output_text};
   const result=await protocol.stagedResponse(request,async(stage,stageRequest)=>{
     const d=diagnostics[stageIndex++];
     if(!d||d.encounter!==encounter||d.stage!==stage||stageRequest.store!==false||
        stageRequest.input[1].content!==request.input[1].content){
       mismatch=true;throw Error("Stage replay mismatch");
     }
     return {status:d.status,output_text:d.output_text};
   });
   if(!isDeepStrictEqual({encounter,...result},raw)){
     mismatch=true;throw Error("Assembled response mismatch");
   }
   return result;
 }}};
 const replay=await canonical.runLocalSyntheticDialecticalSequence({client,model:MODEL,
   allowLocalSynthetic:true,maxCalls:3,retrievalMode:report.retrieval_mode});
 const {model_revision,prompt_mode,external_model_calls,runtime_failures,instruction_variant="baseline",...original}=report;
 if(staged){delete original.physical_model_calls;delete original.physical_model_call_budget;}
 // Canonical drafts contain objects created in separate vm contexts. Compare
 // their exact persisted JSON values, not realm-specific object prototypes.
 const persisted=value=>JSON.parse(JSON.stringify(value));
 if(mismatch||index!==attempted.length||(staged&&stageIndex!==diagnostics.length)||!isDeepStrictEqual(persisted(replay),persisted(original)))throw Error("Sequence report does not reproduce from recorded output");
 let diagnosticIndex=0;
 const rows=replay.rows.map(row=>{
   const encounter=row.model_request_attempted?++diagnosticIndex:null;
   const raw=encounter===null?null:(staged?assembled:diagnostics)[encounter-1];
   // Staged assembly is not a raw model generation. Keep the receipts separate.
   const final_answer=raw?.output_text??null;
   const rawStages=staged&&encounter!==null?diagnostics.filter(d=>d.encounter===encounter).map(d=>({stage:d.stage,status:d.status,output_text:d.output_text,answer_sha256:createHash("sha256").update(d.output_text,"utf8").digest("hex"),generated_tokens:d.generated_tokens})):[];
   const d=row.status==="structurally_validated"?row.draft:null;
   return {id:row.id,status:row.status,previous_statement:row.previous_statement??null,
     new_source:row.new_source??null,next_hypothesis:row.next_hypothesis??null,
     transition:row.transition??null,retrieval_basis:row.retrieval_basis??null,
     recorded_final_answer:staged?null:final_answer,recorded_answer_sha256:!staged&&final_answer!==null?createHash("sha256").update(final_answer,"utf8").digest("hex"):null,
     ...(staged?{recorded_stage_answers:rawStages,assembled_protocol_response:raw,assembled_response_sha256:raw?sha(raw):null}:{}),
     candidate:d?{relation:d.relation,reason:d.reason,uncertainty:d.uncertainty,
       quote:d.source_anchor?.quote??null,contribution:d.contribution??null,preserved:d.preserved??null,
       changed:d.changed??null,alternative:d.alternative??null,open_question:d.open_question??null}:null,assessment:null};
 });
 const worksheet={format:"aha-sequence-development-review-v1",mode:"synthetic",
   canonical_commit:pin.commit,report_sha256:sha(report),diagnostics_sha256:sha(diagnostics),
   instruction_variant, instruction_execution_authenticated:false,
   ...(staged?{physical_model_calls:diagnostics.length,assembled_responses_sha256:sha(assembled),stage_protocol_replayed:true}:{}),
   replay_matches_recorded_report:true,source_identity_replayed:true,inference_replayed:false,
   model_execution_authenticated:false,external_model_calls:0,semantic_value_verified:false,
   independent_quality_verified:false,canonical_write:false,persistent_write:false,
   rubric:{dimensions:DIMENSIONS,scale:"0=absent or wrong, 1=partial, 2=strong",
     contribution:"Source fidelity and novelty must both be strong, other dimensions at least partial.",
     abstention:"Assess justified abstention separately from positive drafts.",
     sequence:"Judge whether valid earlier content is retained and changes are grounded. Inspect recorded final answers for failures, but never treat a rejected answer as an accepted candidate."},
   initial_hypothesis:replay.initial_hypothesis,rows};
 return {...worksheet,worksheet_id:sha(worksheet)};
}
if(require.main===module){
 (async()=>{const [root,dir,...extra]=process.argv.slice(2);
   if(!root||!dir||extra.length)throw Error("Usage: canonical-sequence-review.cjs UPSTREAM RESULT_DIR");
   const report=read(path.join(dir,"report.json"));
   const staged=report.instruction_variant==="staged-norwegian-v1";
   const diagnostics=read(path.join(dir,staged?"stage-diagnostics.json":"diagnostics.json"));
   const assembled=staged?read(path.join(dir,"assembled-responses.json")):null;
   process.stdout.write(JSON.stringify(await prepare(root,report,diagnostics,assembled),null,2)+"\n");
 })().catch(e=>{console.error(e.message);process.exitCode=1;});
}
module.exports={prepare};

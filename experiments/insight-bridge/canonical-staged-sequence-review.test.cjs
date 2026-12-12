"use strict";
const test=require("node:test"),assert=require("node:assert/strict"),path=require("node:path");
const {pathToFileURL}=require("node:url");
const {verify}=require("./canonical-quality.cjs"),{prepare}=require("./canonical-sequence-review.cjs");
const root=process.env.AHA_CANONICAL_QUALITY_ROOT;
if(!root)throw Error("AHA_CANONICAL_QUALITY_ROOT required");
const rev="70d244cc86ccca08cf5af4e1e306ecf908b1ad5e",model="Qwen3-1.7B:thinking";
async function sample(incomplete=false){
 const base=verify(root),imp=name=>import(pathToFileURL(path.join(base,name)).href);
 const api=await imp("server/ahaDialecticalModelPilotV1.js"),protocol=await imp("experiments/dialectical-qwen3-reference/staged-sequence.mjs");
 const diagnostics=[],assembled=[];
 let encounter=0;
 const client={responses:{create:async req=>{
   encounter++;
   const response=await protocol.stagedResponse(req,async(stage,request)=>{
     const data=JSON.parse(request.input[1].content);
     const decision={relation:encounter===2?"insufficient_evidence":"new_condition",
       reason:encounter===2?"Ingen relevant ny måling.":"En ny mulig betingelse.",
       uncertainty:"Virkningen kan avhenge av erfaring."};
     const body={incoming_quote:data.new_source,
       contribution:encounter===1?"Felles merkeregler kan hjelpe gjester dersom forkortelsene er forståelige.":"Forståelig merking og kjennskap til tidligere forestillinger kan påvirke gjenfinningen.",
       preserved:"Felles merking kan fortsatt hjelpe.",changed:"Tilgang til relevant kunnskap kan være en betingelse.",
       alternative:"Ulik erfaring kan bidra.",open_question:"Hva skjer når erfaring og registertilgang holdes like?"};
     const raw={call:diagnostics.length+1,encounter,stage,status:incomplete?"incomplete":"completed",mode:"thinking",revision:rev,parameters:1720574976,
       generated_tokens:100,thinking_tokens:20,answer_tokens:79,prompt_tokens:300,generation_seconds:1,
       output_text:incomplete?"":JSON.stringify(stage==="decision"?decision:body)};
     diagnostics.push(raw);return {status:raw.status,output_text:raw.output_text};
   });
   assembled.push({encounter,...response});return response;
 }}};
 const report=await api.runLocalSyntheticDialecticalSequence({client,model,maxCalls:3,allowLocalSynthetic:true,retrievalMode:"lineage_anchor"});
 return JSON.parse(JSON.stringify({report:{...report,model_revision:rev,prompt_mode:"thinking",external_model_calls:0,runtime_failures:0,
  instruction_variant:protocol.PROTOCOL,physical_model_calls:diagnostics.length,physical_model_call_budget:6},diagnostics,assembled}));
}
test("staged raw responses reproduce the canonical sequence; abstention uses no contribution call",async()=>{
 const {report,diagnostics,assembled}=await sample();
 assert.equal(report.structurally_valid,3);assert.equal(diagnostics.length,5);
 const w=await prepare(root,report,diagnostics,assembled);
 assert.equal(w.stage_protocol_replayed,true);assert.equal(w.physical_model_calls,5);
 assert.equal(w.rows[0].recorded_stage_answers.length,2);
 assert.equal(w.rows[1].recorded_stage_answers.length,1);
 assert.equal(w.rows[1].recorded_stage_answers[0].stage,"decision");
 assert.equal(w.rows[1].candidate.relation,"insufficient_evidence");
 assert.equal(w.rows[1].transition,"retain");
 assert.equal(w.rows[2].previous_statement,w.rows[0].candidate.contribution);
 assert.equal(w.rows[0].recorded_final_answer,null);
 assert.match(w.rows[0].assembled_response_sha256,/^[0-9a-f]{64}$/);
 assert.equal(w.inference_replayed,false);assert.equal(w.semantic_value_verified,false);
});
test("tampered stage, assembled response, token budget or physical count is rejected",async()=>{
 const {report,diagnostics,assembled}=await sample();
 let d=structuredClone(diagnostics);d[0].stage="contribution";
 await assert.rejects(prepare(root,report,d,assembled),/does not reproduce/);
 d=structuredClone(diagnostics);d[0].generated_tokens=1025;
 await assert.rejects(prepare(root,report,d,assembled),/runtime receipt/);
 const a=structuredClone(assembled);a[0].output_text+=" ";
 await assert.rejects(prepare(root,report,diagnostics,a),/does not reproduce/);
 await assert.rejects(prepare(root,{...report,physical_model_calls:6},diagnostics,assembled),/Expected current-version/);
 d=structuredClone(diagnostics);d[0].output_text=JSON.stringify({relation:"insufficient_evidence",reason:"No evidence.",uncertainty:"Unknown."});
 await assert.rejects(prepare(root,report,d,assembled),/does not reproduce/);
});
test("an incomplete decision is reviewable but never becomes a candidate",async()=>{
 const {report,diagnostics,assembled}=await sample(true);
 const w=await prepare(root,report,diagnostics,assembled);
 assert.equal(w.rows[0].status,"incomplete_response");
 assert.equal(w.rows[0].recorded_stage_answers.length,1);assert.equal(w.rows[0].candidate,null);
 assert.equal(w.rows[1].status,"chain_deferred");assert.deepEqual(w.rows[1].recorded_stage_answers,[]);
 assert.equal(w.rows[1].assembled_protocol_response,null);
});

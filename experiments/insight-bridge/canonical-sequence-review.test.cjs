"use strict";
const test=require("node:test"),assert=require("node:assert/strict"),path=require("node:path");
const {pathToFileURL}=require("node:url");
const {verify}=require("./canonical-quality.cjs"),{prepare}=require("./canonical-sequence-review.cjs");
const root=process.env.AHA_CANONICAL_QUALITY_ROOT;
if(!root)throw Error("AHA_CANONICAL_QUALITY_ROOT required");
const rev="70d244cc86ccca08cf5af4e1e306ecf908b1ad5e",model="Qwen3-1.7B:thinking";
async function sample(failFirst=false){
 const api=await import(pathToFileURL(path.join(verify(root),"server/ahaDialecticalModelPilotV1.js")).href);
 const diagnostics=[];
 const client={responses:{create:async req=>{
   const data=JSON.parse(req.input[1].content),call=diagnostics.length+1;
   const abstain={relation:"insufficient_evidence",reason:"Ingen ny relevant resultatmåling.",uncertainty:"Virkningen er ukjent.",
     incoming_quote:null,contribution:null,preserved:null,changed:null,alternative:null,open_question:null};
   const d=call===2?abstain:{relation:"new_condition",reason:"Ulike betingelser for gjenfinning.",
     uncertainty:"Andre forskjeller kan ha betydning.",incoming_quote:data.new_source,
     contribution:call===1?"Standardization can support retrieval when users understand the labels.":"Forståelige merkelapper og passende kategorier kan gjøre kostymer lettere å finne.",
     preserved:"Felles merking kan fortsatt hjelpe.",changed:"Brukerens tilgang til relevant kunnskap må også vurderes.",
     alternative:"Erfaring kan bidra til forskjellen.",open_question:"Hvordan påvirker tilgangen til et register resultatet?"};
   const raw={call,status:"completed",mode:"thinking",revision:rev,parameters:1720574976,
      generated_tokens:100,thinking_tokens:20,answer_tokens:79,prompt_tokens:300,generation_seconds:1,
      output_text:failFirst?"invalid":JSON.stringify(d)};
   diagnostics.push(raw);return {status:raw.status,output_text:raw.output_text};
 }}};
 const replay=await api.runLocalSyntheticDialecticalSequence({client,model,allowLocalSynthetic:true,maxCalls:3,retrievalMode:"lineage_anchor"});
 return {report:{...replay,model_revision:rev,prompt_mode:"thinking",external_model_calls:0,runtime_failures:0},diagnostics};
}
test("replay preserves model hypothesis and leaves independent assessment blank",async()=>{
 const {report,diagnostics}=await sample();
 assert.equal(report.structurally_valid,3);
 const w=await prepare(root,report,diagnostics);
 assert.equal(w.rows.length,3);assert.equal(w.rows[1].transition,"retain");
 assert.equal(w.rows[1].previous_statement,w.rows[0].candidate.contribution);
 assert.equal(w.rows[2].previous_statement,w.rows[1].previous_statement);
 assert.equal(w.rows[1].retrieval_basis,"original_lineage_anchor");
 assert.equal(w.replay_matches_recorded_report,true);assert.equal(w.rubric.dimensions.length,6);
 assert.ok(w.rows.every(r=>r.assessment===null&&!Object.hasOwn(r,"author_expected")));
 assert.equal(w.independent_quality_verified,false);assert.equal(w.model_execution_authenticated,false);
});
test("reject altered model text, previous hypothesis, receipt and report counts",async()=>{
 const {report,diagnostics}=await sample();
 let r=structuredClone(report);r.rows[0].draft.contribution+=" fabricated";
 await assert.rejects(prepare(root,r,diagnostics),/does not reproduce/);
 r=structuredClone(report);r.rows[1].previous_statement="Changed previous hypothesis";
 await assert.rejects(prepare(root,r,diagnostics),/does not reproduce/);
 r=structuredClone(report);r.structurally_valid=0;
 await assert.rejects(prepare(root,r,diagnostics),/does not reproduce/);
 const d=structuredClone(diagnostics);d[0].generated_tokens=1537;
 await assert.rejects(prepare(root,report,d),/runtime receipt/);
});
test("stopped sequence cannot invent later candidates",async()=>{
 const {report,diagnostics}=await sample(true);
 const w=await prepare(root,report,diagnostics);
 assert.equal(w.rows[0].status,"rejected_model_output");assert.equal(w.rows[1].status,"chain_deferred");
 assert.equal(w.rows[2].status,"chain_deferred");assert.ok(w.rows.every(r=>r.candidate===null&&r.assessment===null));
});

test("persisted artifact round-trip is independent of vm object prototypes",async()=>{
 const {report,diagnostics}=await sample();
 const serialized=JSON.parse(JSON.stringify(report));
 const w=await prepare(root,serialized,JSON.parse(JSON.stringify(diagnostics)));
 assert.equal(w.replay_matches_recorded_report,true);
 assert.equal(w.rows[0].candidate.quote,serialized.rows[0].draft.source_anchor.quote);
 serialized.rows[0].draft.source_anchor.start_utf16+=1;
 await assert.rejects(prepare(root,serialized,diagnostics),/does not reproduce/);
});

test("instruction variant is explicit but not authenticated by recorded-output replay",async()=>{
 const {report,diagnostics}=await sample();
 const baseline=await prepare(root,report,diagnostics);
 const variant=await prepare(root,{...report,instruction_variant:"critical-norwegian-v1"},diagnostics);
 assert.equal(baseline.instruction_variant,"baseline");
 assert.equal(variant.instruction_variant,"critical-norwegian-v1");
 assert.equal(variant.instruction_execution_authenticated,false);
 assert.notEqual(variant.worksheet_id,baseline.worksheet_id);
 assert.deepEqual(variant.rows,baseline.rows);
 await assert.rejects(prepare(root,{...report,instruction_variant:"unrecognized"},diagnostics),/Expected current-version/);
});
test("rejected answer remains reviewable without becoming a candidate or an invented later answer",async()=>{
 const {report,diagnostics}=await sample(true);
 const w=await prepare(root,report,diagnostics);
 assert.equal(w.rows[0].recorded_final_answer,"invalid");
 assert.match(w.rows[0].recorded_answer_sha256,/^[0-9a-f]{64}$/);
 assert.equal(w.rows[0].candidate,null);
 for(const row of w.rows.slice(1)){
   assert.equal(row.recorded_final_answer,null);
   assert.equal(row.recorded_answer_sha256,null);
   assert.equal(row.candidate,null);
 }
});

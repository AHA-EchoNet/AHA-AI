"use strict";
const test=require("node:test"),assert=require("node:assert/strict");
const {summarize}=require("./compare-micro-transfer.cjs");
const sha=c=>c.repeat(64);
function fixture(){
  const pre={mode:"demo",shared_tokenizer:true,equal_optimizer_steps:true,arms:[]},arms={};
  for(const [i,arm] of ["demo","mixed"].entries()){
    const base=sha(String(i+1)),trained=sha(String(i+3));
    pre.arms.push({arm,steps:400,seed:42,batch_size:4,parameters:100,checkpoint_sha256:base,supervised_tokens:{demo:10+i}});
    arms[arm]={training:{mode:"synthetic",base_sha256:base,trained_sha256:trained,training_sha256:sha("a"),steps:300,seed:42,training_cases:12,external_model_calls:0,canonical_write:false}};
    for(const phase of ["before","after"]){
      arms[arm][phase]={receipt:{mode:"synthetic",checkpoint_sha256:phase==="before"?base:trained,tokenizer_sha256:sha("f"),external_model_calls:0},
        audit:{mode:"synthetic",attempted:4,runtime_errors:0,legacy_order_only:0,canonical_write:false,semantic_value_verified:false,independent_quality_verified:false,
          completed:4,parsed_objects:0,canonical_valid:0,unique_quotes:0,training_match_flags:0,rows:Array.from({length:4},(_,j)=>({id:String(j),input_sha256:sha("b")}))}};
    }
  }
  return [pre,arms];
}
test("four paired evaluation cells, explicit unequal token budget",()=>{
  const [p,a]=fixture();a.mixed.after.audit.canonical_valid=2;
  const r=summarize(p,a);assert.equal(r.after_mixed_minus_demo,2);
  assert.equal(r.equal_pretraining_token_budget,false);assert.equal(r.semantic_synthesis_verified,false);
});
test("checkpoint, tokenizer and training mismatches rejected",()=>{
  for(const change of [
    a=>a.mixed.training.base_sha256=sha("9"),
    a=>a.mixed.after.receipt.checkpoint_sha256=sha("9"),
    a=>a.mixed.after.receipt.tokenizer_sha256=sha("9"),
    a=>a.mixed.training.training_sha256=sha("9")]){
    const [p,a]=fixture();change(a);assert.throws(()=>summarize(p,a),/mismatch|Unverified|Different/);
  }
});
test("case substitution, runtime errors, legacy order and unequal steps rejected",()=>{
  for(const change of [
    (p,a)=>a.mixed.after.audit.rows[0].id="wrong",
    (p,a)=>a.mixed.after.audit.runtime_errors=1,
    (p,a)=>a.mixed.after.audit.legacy_order_only=1,
    (p,a)=>p.arms[1].steps=401]){
    const [p,a]=fixture();change(p,a);assert.throws(()=>summarize(p,a),/Different|Unverified|Unequal/);
  }
});

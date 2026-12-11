"use strict";
const test=require("node:test"),assert=require("node:assert/strict");
const {diagnose,audit,hash}=require("./micro-synthesis-audit.cjs");
const example={id:"x0",prior:"En fast metode kan støtte presisjon.",incoming:"I en fiktiv prøve ble resultatet dårligere. Erfaringen var ulik.",expected:"contribution"};
const decision={relation:"new_condition",reason:"Metoden kan ha en begrensning.",incoming_quote:"Resultatet ble dårligere.",contribution:"Presisjon kan variere med erfaring.",preserved:"Metoden kan fortsatt støtte presisjon.",changed:"Effekten må avgrenses.",alternative:"Erfaring kan forklare forskjellen.",open_question:"Hva skjer ved lik erfaring?",uncertainty:"Årsaken er ikke isolert."};
const training=[{id:"t",decision:{...decision,contribution:"En tidligere formulering som kan kopieres."}}];
const raw=d=>({status:"completed",output_text:JSON.stringify(d),generated_tokens:120});
test("unmodified raw response is diagnosed without repairing invalid source quote",()=>{
  const r=raw(decision),before=JSON.stringify(r);
  const a=diagnose(r,example,training);
  assert.equal(a.parse_status,"object");assert.equal(a.complete_field_set,true);
  assert.equal(a.quote_status,"not_in_source");assert.equal(JSON.stringify(r),before);
  assert.equal(diagnose(raw({...decision,incoming_quote:"ble resultatet dårligere."}),example,training).quote_status,"unique");
});
test("incomplete JSON, invalid objects and missing fields stay distinct",()=>{
  assert.equal(diagnose({status:"incomplete",output_text:'{"relation":'},example,training).parse_status,"invalid_json");
  assert.equal(diagnose(raw([]),example,training).parse_status,"not_object");
  assert.equal(diagnose(raw({relation:"unknown"}),example,training).invalid_relation,true);
  assert.ok(diagnose(raw({relation:"duplicate"}),example,training).missing_fields.includes("uncertainty"));
});
test("repetition, input copying and exact training reuse are flags only",()=>{
  const d={...decision,contribution:training[0].decision.contribution,preserved:example.prior,changed:example.prior.toUpperCase(),open_question:"Ikke et spørsmål."};
  const a=diagnose(raw(d),example,training);
  assert.deepEqual(a.repeated_prose_fields,[["preserved","changed"]]);
  assert.deepEqual(a.exact_prior_or_source_copies,["preserved","changed"]);
  assert.ok(a.exact_training_field_matches.some(x=>x.output_field==="contribution"&&x.training_field==="contribution"));
  assert.equal(a.question_mark_present,false);
});
test("suppression cannot conceal draft fields in diagnostics",()=>{
  assert.equal(diagnose(raw({...decision,relation:"duplicate"}),example,training).abstention_contains_draft,true);
  const d={...decision,relation:"duplicate"};
  for(const k of ["incoming_quote","contribution","preserved","changed","alternative","open_question"])d[k]=null;
  assert.equal(diagnose(raw(d),example,training).abstention_contains_draft,false);
});
function artifacts(){
  const cases=Array.from({length:12},(_,i)=>({...example,id:"x"+i}));
  const report={format:"aha-dialectical-quality-report-v1",mode:"synthetic",model:"test",model_requests_attempted:1,structurally_valid:0,
    rows:cases.map((c,i)=>({id:c.id,model_request_attempted:i===0,status:i===0?"rejected_model_output":"budget_deferred"}))};
  return [report,[raw(decision)],{format:"aha-dialectical-quality-v1",mode:"synthetic",cases},
    {format:"aha-micro-synthesis-training-v1",mode:"synthetic",cases:Array.from({length:12},(_,i)=>({...training[0],id:"t"+i}))}];
}
test("legacy diagnostic order is disclosed and canonical rejection retained",()=>{
  const a=audit(...artifacts());assert.equal(a.canonical_valid,0);assert.equal(a.legacy_order_only,1);
  assert.equal(a.rows[0].canonical_status,"rejected_model_output");assert.equal(a.semantic_value_verified,false);
});
test("request hashes and canonical accounting fail closed",()=>{
  const [report,diagnostics,fixture,training]=artifacts();
  diagnostics[0].input_sha256=hash(JSON.stringify({previous_statement:example.prior,new_source:example.incoming}));
  assert.equal(audit(report,diagnostics,fixture,training).legacy_order_only,0);
  diagnostics[0].input_sha256="wrong";assert.throws(()=>audit(report,diagnostics,fixture,training),/input mismatch/);
  assert.throws(()=>audit(report,[],fixture,training),/accounting/);
  report.structurally_valid=1;assert.throws(()=>audit(report,diagnostics,fixture,training),/accounting/);
});

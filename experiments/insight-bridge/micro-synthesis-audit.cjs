"use strict";
// Read-only diagnostics. Never change the canonical decision or repair output.
const fs=require("node:fs"),path=require("node:path"),{createHash}=require("node:crypto");
const {verify}=require("./canonical-quality.cjs");
const FIELDS=["relation","reason","incoming_quote","contribution","preserved","changed","alternative","open_question","uncertainty"];
const DRAFT=FIELDS.slice(2,8),PROSE=["reason","contribution","preserved","changed","alternative","open_question","uncertainty"];
const POS=["new_condition","counterexample","scope_extension","hidden_assumption","new_mechanism","unresolved_tension"];
const NEG=["duplicate","unrelated","insufficient_evidence"];
const norm=s=>s.normalize("NFC").toLocaleLowerCase("nb").trim().replace(/\s+/gu," ").replace(/[.!?]+$/u,"");
const hash=s=>createHash("sha256").update(s).digest("hex");
const nonempty=v=>typeof v==="string"&&v.trim().length>0;
const read=p=>{const b=fs.readFileSync(p);if(b.length>512000)throw Error("Synthetic artifact too large");return JSON.parse(b);};
function diagnose(raw,example,training){
  if(!raw||!["completed","incomplete","runtime_error","invalid_runtime_response"].includes(raw.status))throw Error("Unknown runtime status");
  const base={runtime_status:raw.status,parse_status:"not_available",generated_tokens:raw.generated_tokens??null,
    complete_field_set:false,relation:null,missing_fields:[],extra_fields:[],empty_required_fields:[],
    invalid_relation:false,quote_status:"not_applicable",repeated_prose_fields:[],exact_prior_or_source_copies:[],
    exact_training_field_matches:[],question_mark_present:null,abstention_contains_draft:false};
  if(raw.status==="runtime_error"||raw.status==="invalid_runtime_response")return base;
  if(typeof raw.output_text!=="string"||raw.output_text.length>16000)throw Error("Invalid raw output");
  base.output_sha256=hash(raw.output_text);
  let d;
  try{d=JSON.parse(raw.output_text);}catch{return {...base,parse_status:"invalid_json"};}
  if(!d||typeof d!=="object"||Array.isArray(d))return {...base,parse_status:"not_object"};
  base.parse_status="object";
  base.missing_fields=FIELDS.filter(k=>!Object.hasOwn(d,k));
  base.extra_fields=Object.keys(d).filter(k=>!FIELDS.includes(k));
  base.complete_field_set=!base.missing_fields.length&&!base.extra_fields.length;
  base.relation=typeof d.relation==="string"&&[...POS,...NEG].includes(d.relation)?d.relation:null;
  base.invalid_relation=base.relation===null;
  const positive=POS.includes(base.relation),negative=NEG.includes(base.relation);
  base.empty_required_fields=(positive?["reason","uncertainty",...DRAFT]:["reason","uncertainty"]).filter(k=>!nonempty(d[k]));
  if(negative)base.abstention_contains_draft=DRAFT.some(k=>Object.hasOwn(d,k)&&d[k]!==null);
  if(positive||nonempty(d.incoming_quote)){
    const q=d.incoming_quote;
    if(!nonempty(q))base.quote_status="missing";
    else {
      const at=example.incoming.indexOf(q);
      base.quote_status=q.length<12?"too_short":at<0?"not_in_source":example.incoming.indexOf(q,at+1)>=0?"ambiguous":"unique";
    }
  }
  if(positive)base.question_mark_present=nonempty(d.open_question)&&d.open_question.trim().endsWith("?");
  const seen=new Map();
  for(const k of PROSE){
    if(!nonempty(d[k]))continue;
    const value=norm(d[k]);
    if(!value)continue;
    if(seen.has(value))base.repeated_prose_fields.push([seen.get(value),k]);else seen.set(value,k);
    if([example.prior,example.incoming,d.incoming_quote].filter(nonempty).some(s=>norm(s)===value))
      base.exact_prior_or_source_copies.push(k);
    // Exact long field matches, excluding quote/relation and boilerplate.
    // This is a memorization indicator, not proof of memorization or novelty.
    if(value.length>=24){
      for(const t of training){
        for(const field of PROSE){
          if(nonempty(t.decision[field])&&norm(t.decision[field])===value)
            base.exact_training_field_matches.push({output_field:k,training_id:t.id,training_field:field});
        }
      }
    }
  }
  return base;
}
function audit(report,diagnostics,fixture,training){
  if(report?.format!=="aha-dialectical-quality-report-v1"||report.mode!=="synthetic"||
     fixture?.format!=="aha-dialectical-quality-v1"||fixture.mode!=="synthetic"||
     training?.format!=="aha-micro-synthesis-training-v1"||training.mode!=="synthetic"||
     !Array.isArray(report.rows)||!Array.isArray(diagnostics)||!Array.isArray(fixture.cases)||
     !Array.isArray(training.cases)||fixture.cases.length!==12||training.cases.length!==12)
    throw Error("Fixed synthetic artifacts required");
  const attempted=report.rows.filter(r=>r.model_request_attempted===true);
  if(report.rows.length!==12||report.rows.some((r,i)=>r.id!==fixture.cases[i].id)||
     attempted.length!==report.model_requests_attempted||diagnostics.length!==attempted.length||
     attempted.length<1||attempted.length>12||new Set(attempted.map(r=>r.id)).size!==attempted.length||
     report.structurally_valid!==attempted.filter(r=>r.status==="structurally_validated").length)
    throw Error("Inconsistent canonical accounting");
  const rows=attempted.map((r,i)=>{
    const c=fixture.cases.find(c=>c.id===r.id),raw=diagnostics[i];
    const input_hash=hash(JSON.stringify({previous_statement:c.prior,new_source:c.incoming}));
    if(raw.input_sha256!==undefined&&raw.input_sha256!==input_hash)throw Error("Diagnostic input mismatch");
    if(r.status==="structurally_validated"&&raw.status!=="completed")throw Error("Canonical/runtime mismatch");
    return {id:r.id,canonical_status:r.status,expected_author_label:c.expected,input_sha256:input_hash,
            input_binding:raw.input_sha256===undefined?"legacy_order_only":"request_hash",...diagnose(raw,c,training.cases)};
  });
  const count=f=>rows.filter(f).length;
  return {format:"aha-micro-synthesis-audit-v1",mode:"synthetic",model:report.model,
    attempted:rows.length,canonical_valid:count(r=>r.canonical_status==="structurally_validated"),
    completed:count(r=>r.runtime_status==="completed"),incomplete:count(r=>r.runtime_status==="incomplete"),
    runtime_errors:count(r=>["runtime_error","invalid_runtime_response"].includes(r.runtime_status)),
    parsed_objects:count(r=>r.parse_status==="object"),complete_field_sets:count(r=>r.complete_field_set),
    unique_quotes:count(r=>r.quote_status==="unique"),
    source_quote_failures:count(r=>["missing","too_short","not_in_source","ambiguous"].includes(r.quote_status)),
    repeated_prose:count(r=>r.repeated_prose_fields.length>0),
    exact_copy_flags:count(r=>r.exact_prior_or_source_copies.length>0),
    training_match_flags:count(r=>r.exact_training_field_matches.length>0),
    legacy_order_only:count(r=>r.input_binding==="legacy_order_only"),
    independent_quality_verified:false,semantic_value_verified:false,canonical_write:false,rows};
}
function auditDirectory(root,dir){
  const base=verify(root);
  return audit(read(path.join(dir,"report.json")),read(path.join(dir,"diagnostics.json")),
    read(path.join(base,"server/fixtures/aha-dialectical-quality-v1.json")),
    read(path.join(__dirname,"dialectical-synthesis-training.json")));
}
if(require.main===module){
  try{
    const [root,dir,out,...rest]=process.argv.slice(2);
    if(!root||!dir||!out||rest.length)throw Error("Usage: micro-synthesis-audit.cjs UPSTREAM RESULT_DIR NEW_OUTPUT");
    fs.writeFileSync(out,JSON.stringify(auditDirectory(root,dir),null,2)+"\n",{flag:"wx",mode:0o600});
  }catch(e){console.error(e.message);process.exitCode=1;}
}
module.exports={diagnose,audit,auditDirectory,hash};

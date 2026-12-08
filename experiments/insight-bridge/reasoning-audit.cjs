"use strict";
// Independently replay a supplied trace bottom-up; never promote assumptions to facts.
const {prepare}=require("./hypothesis-review.cjs");
const {isDeepStrictEqual:eq}=require("node:util");
const ATOM=/^[a-z][a-z0-9-]{0,63}$/;
function exact(o,keys){
  return !!o&&typeof o==="object"&&!Array.isArray(o)&&eq(Object.keys(o).sort(),keys.slice().sort());
}
function lit(o){return exact(o,["atom","positive"])&&typeof o.atom==="string"&&ATOM.test(o.atom)&&typeof o.positive==="boolean";}
function audit(root,input,report){
  const issues=[];
  const result=()=>({format:"aha-reasoning-audit-v1",status:issues.length?"rejected":"structurally_consistent",
    issues,truth_verified:false,semantic_review_required:true,canonical_write:false});
  const fail=message=>{issues.push(message);return result();};
  if(!exact(input,["review","hypothesis_id","premises","rules","target"])||!lit(input.target)||
     !Array.isArray(input.premises)||input.premises.length>24||!Array.isArray(input.rules)||input.rules.length>16)
    return fail("invalid_input");
  const worksheet=prepare(root,input.review);
  const h=worksheet.hypotheses.find(h=>h.id===input.hypothesis_id);
  if(!h)return fail("unknown_hypothesis");
  const facts=new Map(),rules=new Map(),ruleIds=new Set(),used=new Set();
  for(const p of input.premises){
    if(!exact(p,["literal","evidence_index"])||!lit(p.literal)||!Number.isInteger(p.evidence_index)||
       !h.evidence[p.evidence_index]||used.has(p.evidence_index))return fail("invalid_premise");
    used.add(p.evidence_index);
    const rows=facts.get(p.literal.atom)||[];
    rows.push({positive:p.literal.positive,evidence:h.evidence[p.evidence_index]});
    facts.set(p.literal.atom,rows);
  }
  for(const r of input.rules){
    if(!exact(r,["id","if","then","assumption"])||typeof r.id!=="string"||!ATOM.test(r.id)||
       ruleIds.has(r.id)||!lit(r.then)||facts.has(r.then.atom)||rules.has(r.then.atom)||
       typeof r.assumption!=="string"||!r.assumption.trim()||r.assumption.length>1500||
       !Array.isArray(r.if)||r.if.length<1||r.if.length>6||!r.if.every(lit)||
       new Set(r.if.map(p=>p.atom)).size!==r.if.length)return fail("invalid_rule");
    ruleIds.add(r.id);rules.set(r.then.atom,r);
  }
  // Independent cycle check via elimination of dependency-free rule nodes.
  const pending=new Set(rules.keys());
  while(pending.size){
    const ready=[...pending].filter(atom=>rules.get(atom).if.every(p=>!pending.has(p.atom)));
    if(!ready.length)return fail("cyclic_rules");
    for(const atom of ready)pending.delete(atom);
  }
  const fields=["format","mode","worksheet_sha256","hypothesis_id","target","status","trace",
    "conclusion_verified","truth","review_required","canonical_write","model_called","warning"];
  if(!exact(report,fields)||report.format!=="aha-conditional-reasoning-v1"||report.mode!=="synthetic"||
     report.worksheet_sha256!==worksheet.worksheet_sha256||report.hypothesis_id!==h.id||
     !eq(report.target,input.target)||report.conclusion_verified!==false||report.truth!==null||
     report.review_required!==true||report.canonical_write!==false||report.model_called!==false||
     report.warning!=="Symbolic assignments and rules are supplied assumptions. Derivation is conditional, not a verified real-world claim.")
    return fail("report_binding_or_authority");
  if(!Array.isArray(report.trace)||report.trace.length<1||report.trace.length>137)
    return fail("invalid_trace_size");
  // Identify exactly the necessary ancestor nodes, no unrelated evidence.
  const required=new Set(),queue=[input.target.atom];
  while(queue.length){
    const atom=queue.pop();
    if(required.has(atom))continue;
    required.add(atom);
    if(rules.has(atom))queue.push(...rules.get(atom).if.map(p=>p.atom));
  }
  const checked=new Map();
  for(const step of report.trace){
    if(!step||typeof step.atom!=="string"||!required.has(step.atom)||checked.has(step.atom))
      return fail("unexpected_or_duplicate_step");
    const atom=step.atom;
    let expected;
    if(facts.has(atom)){
      const rows=facts.get(atom),conflict=rows.some(r=>r.positive!==rows[0].positive);
      expected={atom,status:conflict?"conflicting_premises":"source_bound_assignment",
        positive:conflict?null:rows[0].positive,evidence:rows,interpretation_verified:false};
    }else if(rules.has(atom)){
      const r=rules.get(atom);
      if(r.if.some(p=>!checked.has(p.atom)))return fail("dependency_order");
      const dependencies=r.if.map(p=>{
        const d=checked.get(p.atom);
        const status=["conflicting_premises","blocked_conflict"].includes(d.status)?"conflict":
          d.positive===null?"unresolved":d.positive===p.positive?"matches":"opposite";
        return {atom:p.atom,required_positive:p.positive,status};
      });
      const blocked=dependencies.some(d=>d.status!=="matches");
      expected={atom,status:blocked?(dependencies.some(d=>d.status==="conflict")?"blocked_conflict":"blocked_premise"):"conditional_derivation",
        positive:blocked?null:r.then.positive,rule_id:r.id,assumption:r.assumption,
        assumption_verified:false,dependencies};
    }else expected={atom,status:"missing_premise",positive:null};
    if(!eq(step,expected))return fail("step_mismatch:"+atom);
    checked.set(atom,expected);
  }
  if(checked.size!==required.size||!checked.has(input.target.atom)||
      report.trace.at(-1).atom!==input.target.atom)return fail("incomplete_trace");
  const target=checked.get(input.target.atom);
  const status=target.positive===null?target.status:
    target.positive!==input.target.positive?"opposite_literal":target.status;
  if(report.status!==status)return fail("conclusion_mismatch");
  return result();
}
module.exports={audit};
if(require.main===module){
  const [root,inputFile,reportFile]=process.argv.slice(2);
  if(!root||!inputFile||!reportFile)throw Error("Usage: reasoning-audit.cjs UPSTREAM INPUT REPORT");
  const fs=require("node:fs");
  const read=p=>JSON.parse(fs.readFileSync(p,"utf8"));
  const result=audit(root,read(inputFile),read(reportFile));
  console.log(JSON.stringify(result,null,2));
  if(result.status!=="structurally_consistent")process.exitCode=1;
}

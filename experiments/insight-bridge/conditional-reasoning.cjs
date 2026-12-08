"use strict";
// Bounded conditional reasoning over explicitly supplied symbolic premises.
// The hypothesis worksheet verifies source anchors, not their interpretation.
const {prepare}=require("./hypothesis-review.cjs");
const ATOM=/^[a-z][a-z0-9-]{0,63}$/;
function exact(o,keys){
  if(!o||typeof o!=="object"||Array.isArray(o)||
     JSON.stringify(Object.keys(o).sort())!==JSON.stringify(keys.slice().sort()))
    throw Error("Unexpected fields");
}
function literal(o){
  exact(o,["atom","positive"]);
  if(typeof o.atom!=="string"||!ATOM.test(o.atom)||typeof o.positive!=="boolean")
    throw Error("Invalid symbolic literal");
  return o;
}
function reason(root,input){
  exact(input,["review","hypothesis_id","premises","rules","target"]);
  const worksheet=prepare(root,input.review);
  const hypothesis=worksheet.hypotheses.find(h=>h.id===input.hypothesis_id);
  if(!hypothesis)throw Error("Unknown hypothesis");
  if(!Array.isArray(input.premises)||input.premises.length>24||
     !Array.isArray(input.rules)||input.rules.length>16)throw Error("Reasoning limit");
  const facts=new Map(),rules=new Map(),used=new Set(),ruleIds=new Set();
  for(const p of input.premises){
    exact(p,["literal","evidence_index"]);
    const l=literal(p.literal);
    if(!Number.isInteger(p.evidence_index)||p.evidence_index<0||
       p.evidence_index>=hypothesis.evidence.length)throw Error("Unknown evidence anchor");
    // Do not count the same anchor twice or assign it multiple symbolic meanings.
    if(used.has(p.evidence_index))throw Error("Duplicate evidence assignment");
    used.add(p.evidence_index);
    const rows=facts.get(l.atom)||[];
    rows.push({positive:l.positive,evidence:hypothesis.evidence[p.evidence_index]});
    facts.set(l.atom,rows);
  }
  for(const rule of input.rules){
    exact(rule,["id","if","then","assumption"]);
    const l=literal(rule.then);
    if(typeof rule.id!=="string"||!ATOM.test(rule.id)||ruleIds.has(rule.id)||
       rules.has(l.atom)||facts.has(l.atom))throw Error("Ambiguous or duplicate rule conclusion");
    if(typeof rule.assumption!=="string"||!rule.assumption.trim()||rule.assumption.length>1500)
      throw Error("Explicit rule assumption required");
    if(!Array.isArray(rule.if)||rule.if.length<1||rule.if.length>6)
      throw Error("Invalid antecedents");
    const atoms=new Set();
    for(const pre of rule.if){
      literal(pre);
      if(atoms.has(pre.atom))throw Error("Duplicate antecedent");
      atoms.add(pre.atom);
    }
    ruleIds.add(rule.id);rules.set(l.atom,rule);
  }
  const target=literal(input.target);
  // Reject cycles everywhere, including branches not reached by the target.
  const visiting=new Set(),done=new Set();
  function check(atom){
    if(visiting.has(atom))throw Error("Cyclic reasoning rules");
    if(done.has(atom)||!rules.has(atom))return;
    visiting.add(atom);
    for(const p of rules.get(atom).if)check(p.atom);
    visiting.delete(atom);done.add(atom);
  }
  for(const atom of rules.keys())check(atom);
  const trace=[],memo=new Map();
  function visit(atom){
    if(memo.has(atom))return memo.get(atom);
    let item;
    if(facts.has(atom)){
      const rows=facts.get(atom),signs=new Set(rows.map(r=>r.positive));
      item={atom,status:signs.size>1?"conflicting_premises":"source_bound_assignment",
        positive:signs.size>1?null:rows[0].positive,evidence:rows,
        interpretation_verified:false};
    }else if(rules.has(atom)){
      const r=rules.get(atom),dependencies=r.if.map(pre=>{
        const d=visit(pre.atom);
        let status=d.status==="conflicting_premises"||d.status==="blocked_conflict"?"conflict":
          d.positive===null?"unresolved":d.positive!==pre.positive?"opposite":"matches";
        return {atom:pre.atom,required_positive:pre.positive,status};
      });
      const blocked=dependencies.some(d=>d.status!=="matches");
      const conflict=dependencies.some(d=>d.status==="conflict");
      item={atom,status:blocked?(conflict?"blocked_conflict":"blocked_premise"):"conditional_derivation",
        positive:blocked?null:r.then.positive,rule_id:r.id,assumption:r.assumption,
        assumption_verified:false,dependencies};
    }else item={atom,status:"missing_premise",positive:null};
    memo.set(atom,item);trace.push(item);return item;
  }
  const result=visit(target.atom);
  const status=result.positive===null?result.status:
    result.positive!==target.positive?"opposite_literal":
    result.status==="conditional_derivation"?"conditional_derivation":"source_bound_assignment";
  return {format:"aha-conditional-reasoning-v1",mode:"synthetic",
    worksheet_sha256:worksheet.worksheet_sha256,hypothesis_id:hypothesis.id,
    target,status,trace,conclusion_verified:false,truth:null,
    review_required:true,canonical_write:false,model_called:false,
    warning:"Symbolic assignments and rules are supplied assumptions. Derivation is conditional, not a verified real-world claim."};
}
module.exports={reason};
if(require.main===module){
  const [root,file]=process.argv.slice(2);
  if(!root||!file)throw Error("Usage: node conditional-reasoning.cjs UPSTREAM_CHECKOUT FIXTURE.json");
  console.log(JSON.stringify(reason(root,JSON.parse(require("node:fs").readFileSync(file,"utf8"))),null,2));
}

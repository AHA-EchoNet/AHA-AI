"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const os=require("node:os");
const path=require("node:path");
const {evaluate,MODULES}=require("./insight-bridge.cjs");
const root=process.env.AHA_UPSTREAM_ROOT;
if(!root)throw Error("AHA_UPSTREAM_ROOT required");
const hash=s=>crypto.createHash("sha256").update(s).digest("hex");
const first="Alle rapporter hadde de samme nøkkeltallene.";
const second="Hvert lokalt team kunne i tillegg forklare avvik i et eget fritekstfelt.";
const source=first+" "+second;
const candidate={insight:"En delt rapportstruktur kombinerer sammenlignbare nøkkeltall med rom for lokale forklaringer og avvik.",
  type:"tension",abstraction:"Knytter felles nøkkeltall i rapportene til lokalt rom for å forklare avvik i fritekst.",
  evidence:[{quote:first,role:"supports"},{quote:second,role:"supports"}],
  why_it_matters:"Ved utforming av rapporter kan felles nøkkeltall vurderes sammen med fleksible forklaringsfelt.",
  confidence:"medium",uncertainty:"Eksemplet alene dokumenterer ikke bedre resultater.",causal_status:"not_causal"};
function fixture(){
  return {format:"aha-insight-bridge-input-v1",mode:"synthetic",sources:[
    {id:"demo-report-a",source_text:source,source_sha256:hash(source),candidates:[
      structuredClone(candidate),{...structuredClone(candidate),insight:first},
      {...structuredClone(candidate),evidence:[{quote:"Oppdiktet sitat.",role:"supports"},{quote:second,role:"supports"}]}]},
    {id:"demo-report-b",source_text:source,source_sha256:hash(source),candidates:[structuredClone(candidate)]}
  ]};
}
test("real upstream gates; original synthesis vs copying and unsupported evidence",()=>{
  const result=evaluate(root,fixture());
  assert.equal(result.decisions.length,4);
  assert.equal(result.decisions[0].status,"candidate_for_human_review",JSON.stringify(result.decisions[0]));
  assert.equal(result.decisions[1].status,"rejected");
  assert.ok(result.decisions[1].blocking_reasons.includes("insight_literal_source"));
  assert.equal(result.decisions[2].exact_evidence,false);
  assert.equal(result.decisions[2].status,"rejected");
  assert.equal(result.decisions[3].status,"candidate_for_human_review");
  assert.equal(result.relations.length,1);
  assert.equal(result.relations[0].relation,"equivalent");
  for(const k of ["canonical_write","dedupe_write","production_gate_authority","model_called"])assert.equal(result[k],false);
  assert.equal(result.human_review_required,true);
  assert.equal("dedupe_eligible" in result.relations[0],false);
});
test("reject changed source, private context and non-synthetic mode",()=>{
  for(const change of [
    x=>x.sources[0].source_text+=" Endret.",
    x=>x.sources[0].memory="private",
    x=>x.sources[0].candidates[0].assistant_reply="untrusted",
    x=>x.mode="reviewed",
    x=>x.sources[0].id="real-person",
    x=>x.sources[1].id=x.sources[0].id
  ]){
    const input=fixture();change(input);assert.throws(()=>evaluate(root,input));
  }
});
test("upstream changed bytes fail closed",()=>{
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),"aha-insight-"));
  try{
    for(const [name] of MODULES){
      const file=path.join(dir,name);
      fs.mkdirSync(path.dirname(file),{recursive:true});
      fs.copyFileSync(path.join(root,name),file);
    }
    fs.appendFileSync(path.join(dir,MODULES[0][0]),"\n// changed");
    assert.throws(()=>evaluate(dir,fixture()),/blob mismatch/);
  }finally{fs.rmSync(dir,{recursive:true,force:true});}
});

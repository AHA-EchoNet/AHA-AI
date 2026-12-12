"use strict";
const test=require("node:test"),assert=require("node:assert/strict"),fs=require("node:fs"),os=require("node:os"),path=require("node:path");
const {openCanonicalQuality,verify,pin}=require("./canonical-quality.cjs");
const root=process.env.AHA_CANONICAL_QUALITY_ROOT;
if(!root)throw Error("AHA_CANONICAL_QUALITY_ROOT must point to pinned canonical checkout");
test("AHA AI reuses canonical authored reference decisions exactly",async()=>{
 const api=await openCanonicalQuality(root),r=api.reference();
 assert.equal(r.structurally_valid,12);assert.equal(r.contributions,6);assert.equal(r.suppressed,6);
 assert.equal(r.expected_labels_visible,true);assert.equal(r.external_model_calls,0);
 assert.equal(r.independent_quality_verified,false);assert.equal(r.canonical_write,false);
});
test("canonical quality rejects altered modules and missing files",()=>{
 const temp=fs.mkdtempSync(path.join(os.tmpdir(),"aha-canonical-"));
 try{
  for(const name of Object.keys(pin.files)){const target=path.join(temp,name);fs.mkdirSync(path.dirname(target),{recursive:true});fs.copyFileSync(path.join(root,name),target);}
  assert.equal(verify(temp),fs.realpathSync(temp));
  fs.appendFileSync(path.join(temp,"js/ahaDialecticalReview.js"),"\n// altered");
  assert.throws(()=>verify(temp),/hash mismatch/);
  fs.unlinkSync(path.join(temp,"package.json"));
  assert.throws(()=>verify(temp));
 }finally{fs.rmSync(temp,{recursive:true,force:true});}
});
test("AHA AI passes fixed synthetic material through canonical local model adapter",async()=>{
 const api=await openCanonicalQuality(root),calls=[];
 const client={responses:{create:async req=>{calls.push(req);return {status:"completed",output_parsed:{
 relation:"insufficient_evidence",reason:"Test only.",uncertainty:"Test only.",incoming_quote:null,
 contribution:null,preserved:null,changed:null,alternative:null,open_question:null}};}}};
 await assert.rejects(api.runLocal({client,model:"fake",maxCalls:2}),/Explicit local/);
 assert.equal(calls.length,0);
 const r=await api.runLocal({client,model:"fake",maxCalls:2,allowLocalSynthetic:true});
 assert.equal(calls.length,2);assert.equal(r.structurally_valid,2);assert.equal(r.deferred,10);
 for(const c of calls){assert.equal(c.store,false);assert.deepEqual(Object.keys(JSON.parse(c.input[1].content)).sort(),["new_source","previous_statement"]);}
 const w=api.worksheet(r);assert.equal(w.cases.length,12);
 assert.ok(w.cases.every(c=>Object.keys(c).sort().join(",")==="id,new_source,options,previous_statement"));
 assert.equal(w.cases.filter(c=>!c.options.A||!c.options.B).length,10);
 const judgment={worksheet_id:w.worksheet_id,reviewer_id:"test-only",cases:w.cases.map(c=>{
  const ratings={};
  for(const key of ["A","B"]){const o=c.options[key];ratings[key]=!o?null:o.contribution===null?{appropriate:true,reason:"Test only."}:{scores:Object.fromEntries(w.rubric.dimensions.map(d=>[d,0])),reason:"Test only."};}
  return {id:c.id,preferred:"neither",ratings,reason:"Test only."};
 })};
 const score=api.score(r,judgment);
 assert.equal(score.model_unavailable,10);assert.equal(score.totals.model.available,2);assert.equal(score.totals.reference.available,12);
 assert.equal(score.semantic_value_verified,false);assert.equal(score.reviewer_independence_verified,false);
 assert.equal(score.model_execution_authenticated,false);assert.equal(score.canonical_write,false);
 assert.throws(()=>api.score(r,{...judgment,worksheet_id:"stale"}),/stale/);
});

test("all canonical consumer workflows pin the same exact checkout and cover the verified files",()=>{
 const repo=path.resolve(__dirname,"../..");
 for(const name of ["insight-bridge.yml","aha-micro-language.yml","aha-micro-synthesis.yml"]){
   const yaml=fs.readFileSync(path.join(repo,".github/workflows",name),"utf8");
   const section=yaml.match(/repository: EchoNetAHA\/AHA-EchoNet\s+ref: ([0-9a-f]{40})\s+path: upstream-canonical-quality\s+persist-credentials: false\s+sparse-checkout: \|\n([\s\S]*?)\n\s+sparse-checkout-cone-mode: false/);
   assert.ok(section,name);assert.equal(section[1],pin.commit,name);
   const paths=section[2].split("\n").map(s=>s.trim()).filter(Boolean).sort();
   assert.deepEqual(paths,Object.keys(pin.files).sort(),name);
 }
});

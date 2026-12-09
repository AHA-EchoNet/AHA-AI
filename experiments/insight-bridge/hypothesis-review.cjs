"use strict";
// Human-review preparation; never determines whether a hypothesis is true.
const {preview}=require("./cross-domain.cjs");
const crypto=require("node:crypto");
const hash=s=>crypto.createHash("sha256").update(s,"utf8").digest("hex");
const ROLES=["supports","limits","counterexample"];
const DIMENSIONS=["source_accuracy","interpretation_validity","alternative_explanations","falsifiability","usefulness"];
function exact(obj,keys){
  if(!obj||typeof obj!=="object"||Array.isArray(obj)||
      JSON.stringify(Object.keys(obj).sort())!==JSON.stringify(keys.slice().sort()))throw Error("Unexpected fields");
}
function text(v,max=1500){
  if(typeof v!=="string"||!v.trim()||v.length>max)throw Error("Invalid text");
  return v.trim();
}
function prepare(root,input){
  exact(input,["cross_domain","pair","hypotheses"]);
  const report=preview(root,input.cross_domain);
  if(!Array.isArray(input.pair)||input.pair.length!==2||new Set(input.pair).size!==2)
    throw Error("Select two eligible candidate IDs");
  const pair=input.pair.slice().sort();
  const connection=report.connections.find(c=>[c.left.id,c.right.id].sort().every((v,i)=>v===pair[i]));
  if(!connection)throw Error("No eligible cross-domain connection");
  const allowed=new Map(input.cross_domain.fixture.sources.filter(s=>
    [connection.left.source_id,connection.right.source_id].includes(s.id)).map(s=>[s.id,s]));
  if(!Array.isArray(input.hypotheses)||input.hypotheses.length<2||input.hypotheses.length>4)
    throw Error("Provide a hypothesis and at least one alternative");
  const ids=new Set(),claims=new Set();
  const hypotheses=input.hypotheses.map(h=>{
    exact(h,["id","claim","prediction","falsifier","limitations","evidence"]);
    if(typeof h.id!=="string"||!/^h[1-9][0-9]?$/.test(h.id)||ids.has(h.id))throw Error("Invalid hypothesis ID");
    ids.add(h.id);
    const claim=text(h.claim),normalized=claim.normalize("NFC").toLowerCase().replace(/\s+/g," ");
    if(claims.has(normalized))throw Error("Duplicate hypothesis");
    claims.add(normalized);
    const prediction=text(h.prediction),falsifier=text(h.falsifier),limitations=text(h.limitations);
    if(prediction.normalize("NFC").toLowerCase()===falsifier.normalize("NFC").toLowerCase())
      throw Error("Prediction and falsifier must differ");
    if(!Array.isArray(h.evidence)||h.evidence.length<2||h.evidence.length>8)throw Error("Evidence count");
    const used=new Set();
    const evidence=h.evidence.map(e=>{
      exact(e,["source_id","quote","role"]);
      if(!ROLES.includes(e.role)||!allowed.has(e.source_id))throw Error("Invalid evidence source or role");
      const s=allowed.get(e.source_id);
      text(e.quote,4000);
      const start=s.source_text.indexOf(e.quote);
      if(start<0||s.source_text.indexOf(e.quote,start+1)>=0)throw Error("Missing or ambiguous evidence anchor");
      const key=e.source_id+":"+start+":"+e.quote.length;
      if(used.has(key))throw Error("Duplicate evidence anchor");
      used.add(key);
      return {...e,source_sha256:s.source_sha256,start_utf16:start,end_utf16:start+e.quote.length,
        role_verified:false};
    });
    if(!evidence.some(e=>e.role==="supports")||!evidence.some(e=>e.role==="limits"||e.role==="counterexample"))
      throw Error("Include proposed support and a limitation or counterexample");
    return {id:h.id,claim,prediction,falsifier,limitations,evidence,
      status:"unverified_hypothesis",truth:null,assessment:null};
  });
  const worksheet={format:"aha-hypothesis-worksheet-v1",mode:"synthetic",
    upstream_revision:report.upstream_revision,
    connection:{left:connection.left,right:connection.right,relation:connection.relation},
    hypotheses,review_dimensions:DIMENSIONS.map(d=>({dimension:d,assessment:null,comment:null})),
    reviewer:null,review_required:true,canonical_write:false,model_called:false,
    warning:"Evidence roles and hypotheses are supplied, not verified. Exact quotation does not prove support, causality or falsifiability."};
  return {...worksheet,worksheet_sha256:hash(JSON.stringify(worksheet))};
}
module.exports={prepare};
if(require.main===module){
  const [root,file]=process.argv.slice(2);
  if(!root||!file)throw Error("Usage: node hypothesis-review.cjs UPSTREAM_CHECKOUT FIXTURE.json");
  console.log(JSON.stringify(prepare(root,JSON.parse(require("node:fs").readFileSync(file,"utf8"))),null,2));
}

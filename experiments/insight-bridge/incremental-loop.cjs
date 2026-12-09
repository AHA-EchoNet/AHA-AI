"use strict";
// Incremental local synthetic experiment. No background daemon, storage or model calls.
const {preview}=require("./cross-domain.cjs");
const crypto=require("node:crypto");
const hash=x=>crypto.createHash("sha256").update(JSON.stringify(x)).digest("hex");
const key=c=>hash([c.left.id,c.left.source_sha256,c.left.insight,c.right.id,c.right.source_sha256,c.right.insight,c.relation]);
function advance(root,input,previous=[]){
  if(!Array.isArray(previous)||previous.length>112||previous.some(k=>typeof k!=="string"||! /^[a-f0-9]{64}$/.test(k)))throw Error("Invalid previous connection keys");
  const report=preview(root,input);
  const prior=new Set(previous);
  const connections=report.connections.map(c=>({...c,connection_key:key(c),status:"candidate_for_human_review"}));
  const current=new Set(connections.map(c=>c.connection_key));
  return {format:"aha-incremental-insight-preview-v1",mode:"synthetic",
    new_connections:connections.filter(c=>!prior.has(c.connection_key)),
    unchanged_count:connections.filter(c=>prior.has(c.connection_key)).length,
    invalidated_keys:[...prior].filter(k=>!current.has(k)).sort(),
    next_keys:[...current].sort(),review_required:true,
    canonical_write:false,model_called:false,persistent_write:false};
}
module.exports={advance};

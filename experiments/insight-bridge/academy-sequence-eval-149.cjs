"use strict";
const {collect}=require("./academy-holdout-149.cjs");
const {benchmark}=require("./academy-sequence-149.cjs");
const {load}=require("./academy-data-148.cjs");
const {triples}=require("./academy-order-149.cjs");
function evaluate(){
  const {train,...groups}=load();
  const {docs,strict,digest}=collect();
  if(digest!==require("./academy-holdout-149.json").digest) throw Error("Holdout changed");
  const seen=new Set(triples(train).map(t=>t.join(" ")));
  if(triples(docs).some(t=>seen.has(t.join(" ")))) throw Error("Shared training triple");
  return {development:benchmark(Object.values(groups).flat()),extended:benchmark(docs),strict:benchmark(strict)};
}
if(require.main===module) console.log(JSON.stringify(evaluate(),null,2));
module.exports={evaluate};

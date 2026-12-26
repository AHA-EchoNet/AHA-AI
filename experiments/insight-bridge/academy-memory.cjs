"use strict";
const {compare}=require("./dialectical-assessment.cjs");
const events=new Map([["strømbruddet","power"],["vannlekkasjen","water"],
  ["brannalarmen","alarm"],["oppussingen","renovation"]]);
const kinds=["hypotese","påstand","dokumenthenvisning","avvist"];
function review({venue,parts}){
  if(!["butikken","kafeen","parken","hallen","kinoen","klubben"].includes(venue)
      ||!Array.isArray(parts)||parts.length<1||parts.length>12)throw Error("Invalid case");
  const history=[],comparisons=[],excluded=[];
  for(const [i,{kind,event}] of parts.entries()){
    if(["rekkefølge","ukjent","annen"].includes(kind)){excluded.push(i+1);continue}
    if(!events.has(event)||!kinds.includes(kind))throw Error("Invalid annotation");
    // The quantified domain is the single closure in this notebook case.
    const annotation={claim:venue+" / "+event+" / "+kind,subject:venue,
      predicate:"caused-by-"+events.get(event),context:"single-closure",
      conditions:[],quantifier:"all",polarity:kind!=="avvist"};
    for(const prior of history){
      const {relation}=compare(prior.annotation,annotation);
      const tentative=kind==="hypotese"||prior.kind==="hypotese";
      const question=relation==="different_propositions"
        ?"Kan begge hendelsene ha bidratt, og hva skiller forklaringene?"
        :relation==="conditional_conflict"
        ?"Gjelder utsagnene samme stenging, og hva viser den opprinnelige driftsloggen?"
        :"Er det nye utsagnet uavhengig av det tidligere?";
      comparisons.push({earlier:prior.index,later:i+1,relation,tentative,question});
    }
    history.push({index:i+1,kind,annotation});
  }
  return {venue,comparisons,excluded,review_required:true,truth_verified:false,
    contradiction_verified:false,canonical_write:false,revision_allowed:false};
}
module.exports={review};
if(require.main===module){
  const input=require("node:fs").readFileSync(0,"utf8");
  if(input.length>4096)throw Error("Input too long");
  process.stdout.write(JSON.stringify(review(JSON.parse(input))));
}

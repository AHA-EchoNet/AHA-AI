"use strict";
const {hypothesisFixture}=require("./hypothesis-fixture.cjs");
const lit=(atom,positive=true)=>({atom,positive});
function reasoningFixture(){
  return {review:hypothesisFixture(),hypothesis_id:"h1",
    premises:[
      {literal:lit("shared-metrics"),evidence_index:0},
      {literal:lit("local-explanations"),evidence_index:1}
    ],
    rules:[
      {id:"combine",if:[lit("shared-metrics"),lit("local-explanations")],
        then:lit("flexible-standard"),assumption:"Anta at disse to observerte egenskapene sammen utgjør en fleksibel standard."},
      {id:"testable",if:[lit("flexible-standard")],
        then:lit("comparison-candidate"),assumption:"Anta at en fleksibel standard er en egnet kandidat til en kontrollert sammenligning."}
    ],target:lit("comparison-candidate")};
}
module.exports={reasoningFixture,lit};
if(require.main===module)console.log(JSON.stringify(reasoningFixture(),null,2));

"use strict";
const {createSession}=require("./dialectical-event-session.cjs");
const {makeFixture}=require("./dialectical-quality-baseline.cjs");
const corpus=require("./dialectical-quality-cases.json");
async function demo(root){
  const c=corpus.cases.find(x=>x.id==="film-scope");
  // Authored demonstration, not a model-generated insight or verified claim.
  const reviewer=p=>({request_id:p.request_id,relation:"new_condition",
    contribution:"Begrensninger kan flytte kreativ utforskning mellom virkemidler, ikke nødvendigvis redusere den.",
    reason:"De fiktive filmteamene utviklet ulike uttrykk med forskjellige frihetsgrader.",
    prior_evidence_index:1,incoming_evidence_index:1,
    open_question:"Hvilke begrensninger åpner for kreativ utforskning, og hvilke hindrer den?",
    uncertainty:"To oppdiktede situasjoner gir ikke grunnlag for en generell årsakspåstand."});
  const s=createSession(root,{enabled:true,reviewer});
  const queued=s.submit({type:"aha:ingested",origin:"user",input:{fixture:makeFixture(c),
    prior_candidate_ids:["demo-prior:0"],incoming_source_ids:["demo-incoming"]}});
  const reviewed=await s.drain();
  if(queued.pending!==1||reviewed.inbox.length!==1||reviewed.outcome!=="reviewed")throw Error("Demo review failed");
  const proposal=reviewed.inbox[0];
  s.respond(proposal.request_id,"discuss");
  const discussion=s.discussion(proposal.request_id);
  return {format:"aha-dialectical-chat-demo-v1",mode:"synthetic",proposal,discussion,
    reviewer:"authored_demo",model_called:false,truth_verified:false,canonical_write:false,persistent_write:false};
}
module.exports={demo};
if(require.main===module){
  if(process.argv.length!==3)throw Error("Provide pinned upstream checkout");
  demo(process.argv[2]).then(r=>console.log(JSON.stringify(r))).catch(()=>{process.exitCode=1;});
}

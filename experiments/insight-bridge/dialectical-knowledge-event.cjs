"use strict";
// Fixed synthetic reading events, never arbitrary user text or chat output.
const {createSession}=require("./dialectical-event-session.cjs");
const {demo}=require("./dialectical-chat-demo.cjs");
const {makeFixture}=require("./dialectical-quality-baseline.cjs");
const corpus=require("./dialectical-quality-cases.json");
const cases=new Map([
  ["film-reading","film-scope"],
  ["repeat-reading","equivalent-rewording"]
]);
async function encounter(root,sourceId){
  if(!cases.has(sourceId))throw Error("Unknown demo source");
  const c=corpus.cases.find(c=>c.id===cases.get(sourceId));
  const event={source_id:sourceId,origin:"approved_source",type:"aha:ingested",source_text:c.incoming.sentences.join(" ")};
  let insight=null;
  if(sourceId==="film-reading"){
    // Reuse the existing reflection-compatible proposal identity.
    insight=await demo(root);
  }else{
    const session=createSession(root,{enabled:true,reviewer:p=>({request_id:p.request_id,relation:"duplicate",
      contribution:null,reason:"Den nye kilden gjentar den tidligere observasjonen om opptakslisten.",
      prior_evidence_index:null,incoming_evidence_index:null,open_question:null,
      uncertainty:"Ingen vesentlig ny betingelse i dette fiktive eksemplet."})});
    const queued=session.submit({type:event.type,origin:event.origin,input:{fixture:makeFixture(c),
      prior_candidate_ids:["demo-prior:0"],incoming_source_ids:["demo-incoming"]}});
    const result=await session.drain();
    if(queued.pending!==1||result.outcome!=="reviewed"||result.inbox.length!==0)throw Error("Duplicate review failed");
  }
  return {format:"aha-dialectical-knowledge-event-v1",mode:"synthetic",event,insight,
    reviewer:"authored_demo",model_called:false,canonical_write:false,persistent_write:false,truth_verified:false};
}
module.exports={encounter};
if(require.main===module){
  if(process.argv.length!==4)throw Error("Expected upstream and source ID");
  encounter(process.argv[2],process.argv[3]).then(r=>console.log(JSON.stringify(r))).catch(()=>{process.exitCode=1;});
}

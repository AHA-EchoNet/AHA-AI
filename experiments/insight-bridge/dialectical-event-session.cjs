"use strict";
// Synthetic in-memory event lifecycle. The actual browser event hookup,
// privacy authorization, scheduler and persistence are deliberately absent.
const {screen,review}=require("./dialectical-semantic-screen.cjs");
const CAPACITY=496;
function createSession(root,{reviewer,enabled=false}={}){
  if(typeof reviewer!=="function"||typeof enabled!=="boolean")throw Error("Explicit reviewer and boolean enabled required");
  let active=enabled,generation=0,snapshot=null,busy=false;
  const completed=new Map();
  function current(){
    return snapshot?.ids||[];
  }
  function status(){
    const ids=current();
    return {mode:"synthetic",enabled:active,busy,pending:ids.filter(id=>!completed.has(id)).length,
      inbox:ids.flatMap(id=>{
        const c=completed.get(id);
        return c?.result.status==="candidate_for_human_review"&&c.disposition!=="dismissed"
          ?[{...structuredClone(c.result),disposition:c.disposition}]:[];
      }),completed_count:completed.size,canonical_write:false,persistent_write:false};
  }
  function setEnabled(value){
    if(typeof value!=="boolean")throw Error("Invalid enable flag");
    if(value!==active){
      active=value;generation++;snapshot=null;completed.clear();
    }
    return status();
  }
  function submit(event){
    if(!active)return {accepted:false,reason:"disabled"};
    if(event?.type!=="aha:ingested"||!["user","approved_source"].includes(event.origin)){
      return {accepted:false,reason:"ignored_event"};
    }
    if(JSON.stringify(Object.keys(event).sort())!==JSON.stringify(["input","origin","type"]))throw Error("Unexpected event fields");
    const input=structuredClone(event.input);
    const screened=screen(root,input); // fail before changing existing state
    const ids=screened.packets.map(p=>p.request_id);
    if(snapshot&&JSON.stringify(snapshot.ids)===JSON.stringify(ids))return {accepted:true,changed:false,...status()};
    generation++;
    snapshot={input,ids};
    return {accepted:true,changed:true,...status()};
  }
  async function drain(){
    if(!active||!snapshot)return {outcome:"idle",...status()};
    if(busy)return {outcome:"busy",...status()};
    const pending=current().filter(id=>!completed.has(id));
    if(!pending.length)return {outcome:"idle",...status()};
    if(completed.size+Math.min(8,pending.length)>CAPACITY)return {outcome:"session_capacity",...status()};
    const captured=snapshot,version=generation;
    const seen=captured.ids.filter(id=>completed.has(id));
    busy=true;
    let outcome;
    try{
      const result=await review(root,captured.input,async p=>{
        if(!active||generation!==version)throw Error("Stale session");
        return reviewer(p);
      },seen);
      if(!active||generation!==version)outcome="stale_discarded";
      else{
        for(const r of result.results)completed.set(r.request_id,{result:r,disposition:"new"});
        outcome="reviewed";
      }
    }catch{
      outcome=!active||generation!==version?"stale_discarded":"review_failed";
    }finally{busy=false;}
    return {outcome,...status()};
  }
  function respond(id,disposition){
    if(!active||!current().includes(id)||!["dismissed","discuss"].includes(disposition))throw Error("Invalid response");
    const item=completed.get(id);
    if(!item||item.result.status!=="candidate_for_human_review"||item.disposition==="dismissed")throw Error("No active proposal");
    item.disposition=disposition;
    return status();
  }
  function discussion(id){
    if(!active||!snapshot||!current().includes(id))throw Error("No current discussion");
    const item=completed.get(id);
    if(item?.result.status!=="candidate_for_human_review"||item.disposition!=="discuss")throw Error("Explicit discussion selection required");
    const packet=screen(root,snapshot.input).packets.find(p=>p.request_id===id);
    if(!packet)throw Error("Stale discussion");
    const side=s=>({claim:s.claim,source_id:s.source_id,source_sha256:s.source_sha256,
      evidence:s.evidence.map(e=>({quote:e.quote,role:e.role,start_utf16:e.start_utf16,end_utf16:e.end_utf16,role_verified:false}))});
    return {format:"aha-dialectical-discussion-v1",mode:"synthetic",request_id:id,
      prior:side(packet.prior),incoming:side(packet.incoming),
      proposal:structuredClone(item.result),
      conversation_goal:"Undersøk forslaget kritisk. Bevar det som fortsatt holder, utforsk alternativer og la motsetningen stå åpen om nødvendig.",
      question:item.result.open_question,
      source_only:true,trigger_ingest:false,model_called:false,
      truth_verified:false,review_required:true,canonical_write:false,persistent_write:false};
  }
  return {submit,drain,status,setEnabled,respond,discussion};
}
module.exports={createSession};

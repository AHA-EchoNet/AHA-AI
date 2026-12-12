"use strict";
// Synthetic, replayable dialectical revision proposals. Uses the existing
// pinned upstream gate for the initial insight; never establishes truth.
const {evaluate}=require("./insight-bridge.cjs");
const {createHash}=require("node:crypto");
const hash=x=>createHash("sha256").update(JSON.stringify(x)).digest("hex");
const norm=s=>s.normalize("NFC").trim().toLowerCase().replace(/\s+/g," ");
function exact(o,keys){
  if(!o||typeof o!=="object"||Array.isArray(o)||JSON.stringify(Object.keys(o).sort())!==JSON.stringify(keys.slice().sort()))throw Error("Unexpected fields");
}
function text(s,max=1500){
  if(typeof s!=="string"||!s.trim()||s.length>max)throw Error("Invalid text");
  return s.trim();
}
function develop(root,input){
  exact(input,["fixture","initial_candidate_id","turns"]);
  const report=evaluate(root,input.fixture);
  const sources=new Map(input.fixture.sources.map(s=>[s.id,s]));
  const decision=report.decisions.find(d=>d.id===input.initial_candidate_id&&d.status==="candidate_for_human_review");
  if(!decision)throw Error("Initial candidate not eligible");
  const initialSource=sources.get(decision.source_id);
  const candidate=initialSource.candidates[Number(decision.id.split(":").at(-1))];
  const initial={parent_id:null,claim:candidate.insight,source_id:initialSource.id,source_sha256:initialSource.source_sha256,status:"unverified_initial_insight"};
  const history=[{...initial,revision_id:hash(initial)}];
  const used=new Set([initialSource.source_sha256]);
  if(!Array.isArray(input.turns)||input.turns.length>7)throw Error("Invalid turn count");
  for(const t of input.turns){
    exact(t,["source_id","quote","tension","alternative","outcome","claim","preserved","changed","open_question"]);
    const previous=history.at(-1);
    if(previous.claim===null)throw Error("Withdrawn insight requires a new inquiry");
    const source=sources.get(t.source_id);
    if(!source||used.has(source.source_sha256))throw Error("New distinct source required");
    const quote=text(t.quote,4000),start=source.source_text.indexOf(quote);
    if(start<0||source.source_text.indexOf(quote,start+1)>=0)throw Error("Missing or ambiguous quote");
    if(!["retain","revise","unresolved","withdraw"].includes(t.outcome))throw Error("Invalid outcome");
    const claim=t.outcome==="withdraw"?null:text(t.claim);
    if(t.outcome==="withdraw"&&t.claim!==null)throw Error("Withdrawal must not assert a replacement");
    if(t.outcome==="revise"&&norm(claim)===norm(previous.claim))throw Error("Revision must change claim");
    if(["retain","unresolved"].includes(t.outcome)&&claim!==previous.claim)throw Error("Preserve claim when retaining or unresolved");
    const record={parent_id:previous.revision_id,source_id:source.id,source_sha256:source.source_sha256,
      evidence:{quote,start_utf16:start,end_utf16:start+quote.length,role:"proposed_challenge",role_verified:false},
      tension:text(t.tension),alternative:text(t.alternative),outcome:t.outcome,claim,
      preserved:text(t.preserved),changed:text(t.changed),open_question:text(t.open_question),
      status:"proposed_revision_for_human_review"};
    history.push({...record,revision_id:hash(record)});
    used.add(source.source_sha256);
  }
  return {format:"aha-dialectical-history-v1",mode:"synthetic",upstream_revision:report.upstream_revision,
    history,latest_revision_id:history.at(-1).revision_id,review_required:true,
    truth_verified:false,canonical_write:false,persistent_write:false,model_called:false,
    warning:"Tensions, alternatives and revisions are supplied proposals. Exact evidence anchors do not verify their interpretation or usefulness."};
}
module.exports={develop};

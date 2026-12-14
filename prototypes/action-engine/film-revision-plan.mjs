import {reviewFilmStructure} from "./film-structure-review.mjs";
import {reviewFilmAlternatives} from "./film-creative-alternatives.mjs";
import {createFilmAnalysis} from "./film-analysis.mjs";
// A revision plan coordinates evidence, not execution. Dependencies are review gates, not automatic edits.
export const REVISION_AREAS=Object.freeze(["script","director","camera","lighting","editing","sound","post"]);
export function filmRevisionCommand(text){
 return typeof text==="string"&&text.length<=250&&["lag en revisjonsplan for filmen","prioriter forbedringene i filmen"].includes(text.normalize("NFC").trim().toLocaleLowerCase("nb-NO").replace(/\s+/gu," ").replace(/[.!?]$/u,""));
}
export function buildFilmRevisionPlan({state,actor,project,revision,copy,scriptReview}={}){
 if(typeof copy!=="function"||typeof scriptReview!=="function"||!state||typeof actor!=="string"||!actor||typeof project!=="string"||!project||!Number.isSafeInteger(revision)||revision<0)return {status:"clarify",readOnly:true,message:"Gyldig prosjektgrunnlag kreves."};
 // Authorization is performed by the workspace before retrieving the snapshot.
 const structure=reviewFilmStructure({state,project,revision});
 const creative=structure.status==="review"?reviewFilmAlternatives({state,project,revision,text:"foreslå alternative fortellerløsninger"}):null;
 const analysis=createFilmAnalysis({read:()=>({state,revision}),authorize:()=>true,copy,scriptReview}).analyze({actor,project,revision});
 const tasks=[],seen=new Set();
 const phaseOrder=["foundation","story","shooting","editing","sound","delivery"];
 const phaseFor={script:"story",director:"shooting",camera:"shooting",lighting:"shooting",editing:"editing",sound:"sound",post:"delivery"};
 function add({area,kind,code,title,evidence,question,options,command,scope}){
  const signature=JSON.stringify([area,kind,code,evidence]);
  if(seen.has(signature))return;seen.add(signature);
  const phase=["technical","missing"].includes(kind)?"foundation":phaseFor[area];
  tasks.push({id:"review-"+(tasks.length+1),phase,area,kind,code,title,evidence:copy(evidence),...(question?{question}:{}),...(options?{options:copy(options)}:{}),...(command?{suggestedInstruction:command}:{}),scope,requiresHumanReview:true,execution:"none"});
 }
 for(const area of REVISION_AREAS){
  const coverage=analysis.coverage[area];
  if(coverage!=="reviewed")add({area,kind:"missing",code:"coverage-"+coverage,title:"Avklar datagrunnlaget for "+area,evidence:{coverage},scope:"project-metadata"});
 }
 for(const f of analysis.findings){
  if(f.kind==="observation")continue;
  // Sound instruction requires listening and remains a separate optional suggestion.
  add({area:f.area,kind:f.kind,code:f.code,title:f.message,evidence:f.evidence,question:f.question,command:f.suggestedInstruction,scope:["director","camera","lighting"].includes(f.area)?"current-scene":"project-metadata"});
 }
 if(structure.status!=="review")add({area:"script",kind:"missing",code:"structure-unavailable",title:"Avklar filmens fortellingsstruktur",evidence:{status:structure.status,message:structure.message||null},scope:"film-structure"});
 else{
  if(structure.summary.missing)add({area:"script",kind:"missing",code:"missing-scenes",title:"Kompletter manglende sceneopplysninger",evidence:structure.coverage.filter(c=>c.status==="missing"),scope:"film-structure"});
  if(structure.threadCoverage.status!=="registered")add({area:"script",kind:"missing",code:"thread-coverage",title:"Avklar om fortellingstråder er registrert",evidence:{coverage:structure.threadCoverage.status},scope:"film-structure"});
  if(structure.characterContinuity.status!=="review"||structure.characterContinuity.summary?.missing)add({area:"director",kind:"missing",code:"continuity-coverage",title:"Kompletter karakterkontinuitet der det er relevant",evidence:{status:structure.characterContinuity.status,summary:structure.characterContinuity.summary||null},scope:"film-structure"});
  for(const f of structure.findings.filter(f=>f.certainty==="data-gap"))add({area:"script",kind:"missing",code:f.kind,title:"Kontroller registrerte manuskoblinger",evidence:{threadId:f.threadId||null,details:f.evidence},question:f.question,scope:"film-structure"});
  for(const t of creative?.topics||[])add({area:t.kind.startsWith("changed-authored")?"director":"script",kind:"creative",code:t.kind,title:t.question||"Vurder dramaturgiske alternativer",evidence:{details:t.evidence,affected:t.affected},options:t.options,scope:"film-structure"});
 }
 tasks.sort((a,b)=>phaseOrder.indexOf(a.phase)-phaseOrder.indexOf(b.phase)||(a.phase==="foundation"?Number(b.kind==="technical")-Number(a.kind==="technical"):0)||REVISION_AREAS.indexOf(a.area)-REVISION_AREAS.indexOf(b.area));
 // Earlier phases are decision gates, not a claim that every task blocks every other task.
 const phases=phaseOrder.map((id,i)=>({id,taskIds:tasks.filter(t=>t.phase===id).map(t=>t.id),reviewAfter:phaseOrder.slice(0,i).filter(p=>tasks.some(t=>t.phase===p))})).filter(p=>p.taskIds.length);
 const blocked=tasks.filter(t=>t.phase==="foundation");
 return {status:"review",readOnly:true,method:"evidence-linked-revision-plan",project,revision,coverage:{...analysis.coverage,structure:structure.status,continuity:structure.characterContinuity?.status||"missing"},phases,tasks,summary:{technical:tasks.filter(t=>t.kind==="technical").length,dataGaps:tasks.filter(t=>t.kind==="missing").length,creative:tasks.filter(t=>t.kind==="creative").length,reviewGates:blocked.length},releaseReadiness:"not-assessed",limitations:["Prioritering er en foreslått arbeidsrekkefølge, ikke en målt kvalitetsrangering.","Regi, kamera og lys bygger på den aktive scenens metadata, ikke hele filmens bilder.","Fortellingstråder og karakterhistorikk krever registrerte data.","Lyd og klipp må vurderes i faktisk avspilling; ingen instruksjon utføres.","Planen må regenereres etter endringer i prosjektet."]};
}

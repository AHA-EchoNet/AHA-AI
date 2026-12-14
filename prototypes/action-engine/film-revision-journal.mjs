import {buildFilmRevisionPlan,REVISION_AREAS} from "./film-revision-plan.mjs";
// Separate, host-backed revision journal. Never writes the film project.
// Host must provide durable atomic compare-and-swap storage, scoped by project.
// writeHistory(context, expectedHistoryVersion, nextHistory, expectedProjectRevision)
// must reject either version mismatch atomically.
export function filmJournalCommand(text){
 const t=typeof text==="string"&&text.length<=250?text.normalize("NFC").trim().toLocaleLowerCase("nb-NO").replace(/\s+/gu," ").replace(/[.!?]$/u,""):"";
 const commands={"registrer revisjonsgrunnlaget":"baseline","kontroller forbedringene i filmen":"compare","registrer ny revisjonskontroll":"checkpoint","vis filmens revisjonshistorikk":"history"};
 return Object.hasOwn(commands,t)?commands[t]:null;
}
const id=x=>typeof x==="string"&&x.trim().length>0&&x.length<=128;
const families=tasks=>[...new Map(tasks.map(t=>[JSON.stringify([t.area,t.kind,t.code,t.scope]),{area:t.area,kind:t.kind,code:t.code,scope:t.scope}])).values()];
const key=t=>JSON.stringify([t.area,t.kind,t.code,t.scope]);
export function compareFilmRevisionPlans(previous,current){
 if(previous?.project!==current?.project||!id(current?.project)||!Number.isSafeInteger(previous?.revision)||!Number.isSafeInteger(current?.revision)||current.revision<previous.revision||!Array.isArray(previous.tasks)||!Array.isArray(current.tasks))throw Error("invalid comparison");
 const before=families(previous.tasks),after=families(current.tasks),a=new Set(after.map(key)),b=new Set(before.map(key));
 const sameScene=id(previous.activeSceneId)&&previous.activeSceneId===current.activeSceneId;
 const covered=t=>previous.coverage?.[t.area]==="reviewed"&&current.coverage?.[t.area]==="reviewed"&&(t.scope!=="current-scene"||sameScene)&&(t.scope!=="film-structure"||(previous.coverage.structure==="review"&&current.coverage.structure==="review"&&previous.coverage.continuity==="review"&&current.coverage.continuity==="review"));
 const comparable=t=>covered(t)&&t.kind==="technical"&&!after.some(x=>x.area===t.area&&x.kind==="missing");
 return {fromRevision:previous.revision,toRevision:current.revision,sameScene,stillObserved:before.filter(t=>a.has(key(t))&&covered(t)),newlyObserved:after.filter(t=>!b.has(key(t))&&covered(t)),notObservedOnRecheck:before.filter(t=>!a.has(key(t))&&comparable(t)),requiresReview:before.filter(t=>!covered(t)||(!a.has(key(t))&&!comparable(t))),limitations:["Sammenligner funnkategorier, ikke individuelle feil eller medieinnhold.","Et funn som ikke gjentas, er ikke bevis for at filmen er rettet.","Kreative valg og manglende data krever fortsatt vurdering.","Aktiv scene må ha samme eksplisitte ID for sammenligning av opptaksinnstillinger."]};
}
export function createFilmRevisionJournal({read,authorize,copy,scriptReview,readHistory,writeHistory}){
 if([read,authorize,copy,scriptReview,readHistory,writeHistory].some(f=>typeof f!=="function"))throw Error("missing journal dependencies");
 function run({actor,project,revision,text}){
  const mode=filmJournalCommand(text);
  if(!mode||!id(actor)||!id(project)||!Number.isSafeInteger(revision)||revision<0)return {status:"clarify"};
  const context={world:"film",project},saving=mode==="baseline"||mode==="checkpoint";
  for(const key of ["film:workspace","film:analysis:read",...REVISION_AREAS.map(a=>"film:analysis:"+a),"film:revision-history:read",...(saving?["film:revision-history:write"]:[])])if(authorize(actor,key,context)!==true)throw Error("forbidden");
  const snap=copy(read(context));if(snap?.revision!==revision||!snap.state)throw Error("stale context");
  const history=copy(readHistory(context));
  if(!history||history.project!==project||!Number.isSafeInteger(history.version)||history.version<0||!Array.isArray(history.entries)||history.entries.length>100||history.entries.some(e=>e?.plan?.project!==project||!Number.isSafeInteger(e.plan.revision)||!Array.isArray(e.plan.tasks)))throw Error("invalid journal");
  if(mode==="history")return {status:"history",readOnly:true,project,revision,history};
  const plan=buildFilmRevisionPlan({state:snap.state,actor,project,revision,copy,scriptReview});
  if(plan.status!=="review")return plan;
  // Store only finding families and coverage, not dialogue, notes, or the entire project.
  const current={project,revision,activeSceneId:id(snap.state.activeSceneId)?snap.state.activeSceneId:null,coverage:copy(plan.coverage),tasks:families(plan.tasks)};
  const previous=history.entries.at(-1)?.plan;
  if(mode==="baseline"&&previous)return {status:"already-registered",readOnly:true,project,revision};
  if(mode!=="baseline"&&!previous)return {status:"missing",readOnly:true,message:"Registrer et revisjonsgrunnlag først."};
  const comparison=previous?compareFilmRevisionPlans(previous,current):null;
  if(mode==="compare")return {status:"review",readOnly:true,project,revision,comparison};
  if(previous&&revision<=previous.revision)return {status:"no-change",readOnly:true,project,revision};
  if(history.entries.length>=100)return {status:"limit",readOnly:true,message:"Revisjonsloggen har nådd 100 kontrollpunkter."};
  // Recheck both permissions and revision before the independent journal CAS.
  if(authorize(actor,"film:revision-history:write",context)!==true)throw Error("forbidden");
  if(read(context)?.revision!==revision)throw Error("stale context");
  const next={project,version:history.version+1,entries:[...history.entries,{kind:mode,plan:current}]};
  if(writeHistory(context,history.version,copy(next),revision)!==true)throw Error("stale journal");
  return {status:"recorded",readOnly:false,project,revision,journalVersion:next.version,entries:next.entries.length,comparison,filmChanged:false};
 }
 return {run};
}

// Read-only film structure review of registered scene metadata and optional authored narrative threads.
import {reviewCharacterContinuity} from "./film-character-continuity.mjs";
const id=x=>typeof x==="string"&&x.trim().length>0&&x.length<=128;
const dial=x=>Number.isInteger(x)&&x>=0&&x<=100;
export function filmStructureCommand(text){
 return typeof text==="string"&&text.length<=250&&["analyser filmens dramaturgi","analyser filmens fortellingsstruktur"].includes(text.normalize("NFC").trim().toLocaleLowerCase("nb-NO").replace(/\s+/gu," ").replace(/[.!?]$/u,""));
}
export function reviewFilmStructure({state,project,revision}={}){
 const clarify=message=>({status:"clarify",readOnly:true,message});
 const script=state?.script;
 if(!script||!Array.isArray(state.scenes))return {status:"missing",readOnly:true,message:"Manus og sceneoversikt mangler."};
 if(!id(project)||!Number.isSafeInteger(revision)||revision<0||!Number.isSafeInteger(script.draftNumber)||script.draftNumber<1)return clarify("Ugyldig revisjonsgrunnlag.");
 const ids=script.sceneIds,characters=script.characterIds;
 if(!Array.isArray(ids)||ids.length<1||ids.length>100||ids.some(x=>!id(x))||new Set(ids).size!==ids.length||!Array.isArray(characters)||characters.length>100||characters.some(x=>!id(x))||new Set(characters).size!==characters.length||state.scenes.length>ids.length)return clarify("Ugyldig manusrekkefølge eller karakterregister.");
 const byId=new Map(),order=new Map(ids.map((x,i)=>[x,i]));
 for(const s of state.scenes){
  if(!order.has(s?.id)||byId.has(s.id))return clarify("Ukjent eller duplisert scene.");
  byId.set(s.id,s);
 }
 const coverage=[],timeline=[],findings=[],appearances=new Map();
 let prior=null;
 for(const [index,sceneId] of ids.entries()){
  const s=byId.get(sceneId);
  if(!s||!id(s.functionId)||!Array.isArray(s.characterIds)||s.characterIds.some(x=>!characters.includes(x))||new Set(s.characterIds).size!==s.characterIds.length){
   coverage.push({sceneId,index,status:"missing"});prior=null;continue;
  }
  const e={sceneId,index,functionId:s.functionId,title:typeof s.title==="string"?s.title.slice(0,200):null,characterIds:s.characterIds.slice(),pacing:dial(s.pacing)?s.pacing:null,conflictLevel:dial(s.conflictLevel)?s.conflictLevel:null,emotionalWeight:dial(s.emotionalWeight)?s.emotionalWeight:null};
  coverage.push({sceneId,index,status:"reviewed"});timeline.push(e);
  for(const c of e.characterIds){if(!appearances.has(c))appearances.set(c,[]);appearances.get(c).push(sceneId);}
  if(prior&&prior.functionId===e.functionId)findings.push({kind:"repeated-registered-function",certainty:"observation",evidence:[{sceneId:prior.sceneId,functionId:prior.functionId},{sceneId:e.sceneId,functionId:e.functionId}],question:"Tilfører gjentakelsen en ny konsekvens, kontrast eller fordypning?"});
  for(const field of ["pacing","conflictLevel","emotionalWeight"]){
   if(e[field]===null)findings.push({kind:"missing-scene-setting",certainty:"data-gap",evidence:[{sceneId,field}]});
   if(prior&&prior[field]!==null&&e[field]!==null&&Math.abs(e[field]-prior[field])>=40)findings.push({kind:"registered-contrast",certainty:"observation",evidence:[{sceneId:prior.sceneId,field,value:prior[field]},{sceneId,field,value:e[field]}],question:"Er kontrasten i manusinnstillingene et tilsiktet rytmisk eller dramaturgisk skifte?"});
  }
  prior=e;
 }
 const threads=[],threadCoverage={status:"missing",registered:0},data=state.narrativeThreads;
 if(data!==undefined){
  if(!data||data.projectId!==project||data.revision!==revision||data.draftNumber!==script.draftNumber||!Array.isArray(data.threads)||data.threads.length>200)return clarify("Fortellingstrådene må tilhøre samme prosjekt, revisjon og manusutkast.");
  const seen=new Set();
  for(const t of data.threads){
   if(!id(t?.id)||seen.has(t.id)||!["open","resolved","intentionally-open"].includes(t.status)||!Array.isArray(t.setupSceneIds)||!Array.isArray(t.payoffSceneIds)||t.setupSceneIds.length>100||t.payoffSceneIds.length>100||[...t.setupSceneIds,...t.payoffSceneIds].some(x=>!order.has(x))||new Set(t.setupSceneIds).size!==t.setupSceneIds.length||new Set(t.payoffSceneIds).size!==t.payoffSceneIds.length)return clarify("Ugyldig fortellingstråd eller scenereferanse.");
   seen.add(t.id);
   const setups=t.setupSceneIds.map(sceneId=>({sceneId,index:order.get(sceneId)})).sort((a,b)=>a.index-b.index),payoffs=t.payoffSceneIds.map(sceneId=>({sceneId,index:order.get(sceneId)})).sort((a,b)=>a.index-b.index);
   const complete=[...setups,...payoffs].every(e=>coverage[e.index].status==="reviewed");
   threads.push({id:t.id,status:t.status,setups,payoffs,coverage:complete?"linked":"incomplete",source:"author-registered"});
   if(!complete)continue;
   if(t.status==="resolved"&&(!setups.length||!payoffs.length))findings.push({kind:"resolved-thread-missing-link",certainty:"data-gap",threadId:t.id,evidence:[...setups,...payoffs],question:"Koble tråden til etablering og forløsning før den vurderes."});
   if(setups.length&&payoffs.length&&payoffs[0].index<setups[0].index)findings.push({kind:"payoff-before-first-setup",certainty:"observation",threadId:t.id,evidence:[payoffs[0],setups[0]],question:"Er rekkefølgen et bevisst tilbakeblikk, en avsløring før forklaring eller en feil i koblingen?"});
   if(t.status==="open"&&setups.length&&!payoffs.length)findings.push({kind:"registered-open-thread",certainty:"observation",threadId:t.id,evidence:setups,question:"Skal tråden forløses senere eller forbli åpen? Et åpent manusutkast trenger ikke være ferdig."});
  }
  threadCoverage.status="registered";threadCoverage.registered=threads.length;
 }
 const characterReview=reviewCharacterContinuity({state,project,revision});
 const reviewed=timeline.length;
 return {status:reviewed?"review":"missing",readOnly:true,method:"registered-film-structure",draftNumber:script.draftNumber,coverage,summary:{scenes:ids.length,reviewed,missing:ids.length-reviewed,registeredThreads:threads.length},timeline,characterAppearances:[...appearances].map(([characterId,sceneIds])=>({characterId,sceneIds})),characterContinuity:characterReview.status==="review"?{status:"review",summary:characterReview.summary,findings:characterReview.findings}:{status:characterReview.status,message:characterReview.message||"Karakterbuer krever koblede scenedata."},threadCoverage,threads,findings,limitations:["Manusrekkefølge er ikke nødvendigvis kronologisk handling.","Registrerte manusverdier er ikke målte følelser, konflikt eller kvalitet.","Etablering og forløsning analyseres bare for eksplisitt registrerte tråder.","Ingen automatisk tredeling, kvalitetskarakter, manusendring eller påstand om faktisk undertekst."]};
}

import {reviewCharacterDynamics} from "./film-character-dynamics.mjs";
// Host-supplied, revision-bound ordered scene snapshots. Role letters and actor models are not character IDs.
export function characterContinuityCommand(text){
 return typeof text==="string"&&text.length<=250&&["analyser karakterkontinuiteten i filmen","analyser karakterutviklingen gjennom filmen"].includes(text.normalize("NFC").trim().toLocaleLowerCase("nb-NO").replace(/\s+/gu," ").replace(/[.!?]$/u,""));
}
const validId=x=>typeof x==="string"&&x.trim().length>0&&x.length<=128;
const directions=["neutral","guarded","curious","uneasy","resolved"];
export function reviewCharacterContinuity({state,project,revision}={}){
 const clarify=message=>({status:"clarify",readOnly:true,message});
 const script=state?.script,history=state?.filmContinuity;
 if(!script||!history)return {status:"missing",readOnly:true,message:"Filmens manusrekkefølge og koblede scenebilder mangler. Karakterhistorie kan ikke rekonstrueres fra én scene."};
 if(!validId(project)||!Number.isSafeInteger(revision)||revision<0||history.projectId!==project||history.revision!==revision||!Number.isSafeInteger(script.draftNumber)||script.draftNumber<1||history.draftNumber!==script.draftNumber)return clarify("Kontinuitetsgrunnlaget må tilhøre gjeldende prosjekt, manusutkast og revisjon.");
 const ids=script.sceneIds,characters=script.characterIds;
 if(!Array.isArray(ids)||!ids.length||ids.length>100||ids.some(id=>!validId(id))||new Set(ids).size!==ids.length||!Array.isArray(characters)||!characters.length||characters.length>100||characters.some(id=>!validId(id))||new Set(characters).size!==characters.length||!Array.isArray(history.scenes)||history.scenes.length>ids.length)return clarify("Ugyldig eller for stort manusgrunnlag.");
 const byId=new Map();
 for(const item of history.scenes){
  if(!ids.includes(item?.sceneId)||byId.has(item.sceneId))return clarify("Ukjent eller duplisert scene i kontinuitetsgrunnlaget.");
  byId.set(item.sceneId,item);
 }
 const coverage=[],findings=[],profiles=new Map(),lastGoals=new Map(),lastDirections=new Map(),relationships=[];
 const ref=(sceneId,evidence)=>({sceneId,...evidence});
 for(const [order,sceneId] of ids.entries()){
  const item=byId.get(sceneId);
  const gap=reason=>{coverage.push({sceneId,order,status:"missing",reason});lastGoals.clear();lastDirections.clear();};
  if(!item){gap("Scenen mangler.");continue;}
  const map=item.roleCharacterIds;
  if(!map||!characters.includes(map.A)||!characters.includes(map.B)||map.A===map.B){gap("Stabil karakterkobling for rollene A og B mangler.");continue;}
  const r=reviewCharacterDynamics(item.scene);
  if(r.status!=="review"){gap("Scenens replikker eller varigheter er ugyldige.");continue;}
  coverage.push({sceneId,order,status:"reviewed"});
  for(const role of ["A","B"]){
   const characterId=map[role],entry=r.roles[role];
   const appears=item.scene.lines.some(l=>l.role===role);
   if(!appears)continue;
   if(!profiles.has(characterId))profiles.set(characterId,{characterId,appearances:[]});
   const declarations=entry.declarations.map(d=>({target:d.target,polarity:d.polarity,evidence:ref(sceneId,d.evidence)}));
   const authored=entry.authored.shots.map(s=>({sceneId,index:s.index,direction:s.direction,source:"director-assigned"}));
   profiles.get(characterId).appearances.push({sceneId,order,role,declarations,authored:{baseline:entry.authored.baseline,shots:authored}});
   if(!lastGoals.has(characterId))lastGoals.set(characterId,new Map());
   const memory=lastGoals.get(characterId);
   for(const d of declarations){
    const earlier=memory.get(d.target);
    if(earlier&&earlier.evidence.sceneId!==sceneId&&earlier.polarity!==d.polarity)findings.push({kind:"changed-declaration-between-scenes",characterId,target:d.target,certainty:"possible",evidence:[earlier.evidence,d.evidence],question:"Hva har endret det uttalte standpunktet? Er endringen tilsiktet, eller mangler et dramaturgisk mellomledd?"});
    memory.set(d.target,d);
   }
   const prior=lastDirections.get(characterId);
   const first=entry.authored.baseline?{sceneId,index:null,direction:entry.authored.baseline,source:"director-assigned-baseline"}:authored[0];
   if(prior&&first&&prior.direction!==first.direction)findings.push({kind:"changed-authored-direction",characterId,certainty:"observation",evidence:[prior,first],question:"Er forskjellen i regiinstruksjon motivert av sceneskiftet?"});
   const end=authored.at(-1)||first;
   if(end&&directions.includes(end.direction))lastDirections.set(characterId,end);else lastDirections.delete(characterId);
  }
  for(const t of r.tensions){
   relationships.push({sceneId,order,kind:t.kind,certainty:"possible",characterIds:t.evidence.map(e=>map[e.role]),evidence:t.evidence.map(e=>ref(sceneId,e)),question:t.question});
  }
 }
 const reviewed=coverage.filter(c=>c.status==="reviewed").length;
 return {status:reviewed?"review":"missing",readOnly:true,method:"ordered-character-evidence",coverage,summary:{scenes:ids.length,reviewed,missing:ids.length-reviewed,characters:profiles.size},characters:[...profiles.values()],findings,relationships,limitations:["Karakter-ID må være eksplisitt koblet i hver scene. Skuespillermodeller og A/B er ikke identitet.","Uttalte standpunkter og regiinstruksjoner er ikke bevis for indre følelser eller motiver.","Mulige endringer er refleksjonspunkter, ikke kontinuitetsfeil.","Mangler i scenegrunnlaget bryter sammenligningen; ingen historie fylles inn.","Analysen endrer ikke manus, opptak eller regiinstruksjoner."]};
}

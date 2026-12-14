import {reviewFilmStructure} from "./film-structure-review.mjs";
// Read-only creative alternatives and structural what-if analysis; no invented scenes or script writes.
const normalize=text=>typeof text==="string"&&text.length<=250?text.normalize("NFC").trim().toLocaleLowerCase("nb-NO").replace(/\s+/gu," ").replace(/[.!?]$/u,""):"";
export function filmAlternativesCommand(text){
 const t=normalize(text);
 if(t==="foreslå alternative fortellerløsninger")return "alternatives";
 if(t==="vurder alternative plasseringer av scenen")return "placement";
 return null;
}
const recipes={
 "repeated-registered-function":[["behold","Behold gjentakelsen","Kan understreke et motiv eller vise gradvis endring.","Hva tilfører den andre scenen som den første ikke gjør?"],["differentiate","Gi scenene ulike dramaturgiske oppgaver","Kan gi tydeligere utvikling, men svekke en tilsiktet parallell.","Hvilken ny konsekvens eller kontrast skal den andre scenen ha?"],["combine","Undersøk om scenene kan slås sammen","Kan stramme rytmen, men kan fjerne informasjon eller karakterfordypning.","Hvilke replikker, fortellingstråder og opptak må bevares?"]],
 "registered-contrast":[["keep-contrast","Behold kontrasten","Kan gi et tydelig skifte i rytme eller uttrykk.","Er kontrasten motivert av scenens innhold?"],["bridge","Undersøk en tydeligere overgang","Kan gjøre skiftet lettere å forstå, men redusere overraskelsen.","Kan regi, klipp eller lyd binde scenene sammen?"]],
 "registered-open-thread":[["resolve","Vurder en forløsning","Kan gi publikum et tydeligere svar, men redusere tvetydigheten.","Hvilken eksisterende eller ny scene kan bære forløsningen?"],["leave-open","Behold tråden åpen","Kan bevare flertydighet eller forventning.","Er det tydelig at åpenheten er tilsiktet?"]],
 "payoff-before-first-setup":[["nonlinear","Behold den ikke-lineære rekkefølgen","Kan skape nysgjerrighet før forklaringen kommer.","Får publikum nok kontekst når opplysningen senere etableres?"],["reorder","Undersøk etablering før forløsning","Kan gjøre årsakssammenhengen lettere å følge, men svekke mysteriet.","Hva skjer med andre etableringer og karakterbuer ved en flytting?"]],
 "changed-declaration-between-scenes":[["preserve-change","Behold standpunktskiftet","Kan uttrykke karakterutvikling eller bevisst motsetning.","Hvor kan publikum forstå årsaken til skiftet?"],["clarify-transition","Tydeliggjør motivasjonen","Kan gjøre utviklingen mer forståelig, men redusere underteksten.","Kan en eksisterende scene eller regiinstruksjon bære overgangen?"]],
 "changed-authored-direction":[["keep-direction","Behold forskjellen i spillestil","Kan markere et tilsiktet skifte i situasjon.","Hvilken hendelse eller relasjon motiverer uttrykket?"],["review-direction","Vurder kontinuitet i regien","Kan gjøre karakterens utvikling mer sammenhengende, men fjerne kontrast.","Hvilken av de registrerte regiinstruksjonene passer best?"]]
};
function contextFor(review,sceneIds){
 const affected=new Set(sceneIds);
 return {sceneIds:[...affected],threadIds:review.threads.filter(t=>[...t.setups,...t.payoffs].some(e=>affected.has(e.sceneId))).map(t=>t.id),characterIds:review.characterAppearances.filter(c=>c.sceneIds.some(id=>affected.has(id))).map(c=>c.characterId),coverage:{missingScenes:review.summary.missing,threads:review.threadCoverage.status,characters:review.characterContinuity.status}};
}
function orderEffects(review,original,next){
 const before=new Map(original.map((id,i)=>[id,i])),after=new Map(next.map((id,i)=>[id,i]));
 const pairs=ids=>ids.slice(1).map((id,i)=>[ids[i],id]);
 const key=pair=>JSON.stringify(pair),old=pairs(original),fresh=pairs(next),oldSet=new Set(old.map(key)),freshSet=new Set(fresh.map(key));
 const removed=old.filter(p=>!freshSet.has(key(p))),added=fresh.filter(p=>!oldSet.has(key(p)));
 const moved=original.filter(id=>before.get(id)!==after.get(id));
 const threadEffects=[];
 for(const t of review.threads){
  if(t.coverage!=="linked"||!t.setups.length||!t.payoffs.length)continue;
  const first=(list,positions)=>Math.min(...list.map(e=>positions.get(e.sceneId)));
  const a=first(t.payoffs,before)<first(t.setups,before),b=first(t.payoffs,after)<first(t.setups,after);
  if(a!==b)threadEffects.push({threadId:t.id,before:a?"payoff-before-setup":"setup-not-after-payoff",after:b?"payoff-before-setup":"setup-not-after-payoff",sceneIds:[...new Set([...t.setups,...t.payoffs].map(e=>e.sceneId))]});
 }
 const characterEffects=[];
 for(const c of review.characterAppearances){
  const set=new Set(c.sceneIds),a=original.filter(id=>set.has(id)),b=next.filter(id=>set.has(id));
  if(JSON.stringify(a)!==JSON.stringify(b))characterEffects.push({characterId:c.characterId,before:a,after:b});
 }
 return {movedSceneIds:moved,removedAdjacentPairs:removed,addedAdjacentPairs:added,threadEffects,characterEffects,affected:contextFor(review,[...new Set([...moved,...removed.flat(),...added.flat()])])};
}
export function reviewFilmAlternatives({state,project,revision,text,sceneId}={}){
 const mode=filmAlternativesCommand(text);
 if(!mode)return {status:"clarify",readOnly:true,message:"Velg fortelleralternativer eller alternativ sceneplassering."};
 const review=reviewFilmStructure({state,project,revision});
 if(review.status!=="review")return review;
 const limitations=["Kunstneriske konsekvenser er muligheter, ikke verifiserte publikumsreaksjoner.","Bare registrerte koblinger og sceneopplysninger vurderes; manusinnhold og opptak endres ikke.","Ingen rangering av kunstnerisk kvalitet eller automatisk anbefaling."];
 if(mode==="placement"){
  const ids=state.script.sceneIds,index=ids.indexOf(sceneId);
  if(index<0||!review.timeline.some(s=>s.sceneId===sceneId))return {status:"clarify",readOnly:true,message:"Velg en registrert og gjennomgått scene."};
  if(review.summary.missing)return {status:"missing",readOnly:true,message:"Alle scenedata må være registrert før en ny rekkefølge sammenlignes.",coverage:review.coverage};
  const options=[{id:"keep",title:"Behold plasseringen",order:ids.slice(),effects:orderEffects(review,ids,ids)}];
  for(const delta of [-1,1]){
   const target=index+delta;if(target<0||target>=ids.length)continue;
   const order=ids.slice();[order[index],order[target]]=[order[target],order[index]];
   options.push({id:delta<0?"earlier":"later",title:delta<0?"Flytt én plass tidligere":"Flytt én plass senere",order,effects:orderEffects(review,ids,order)});
  }
  return {status:"review",readOnly:true,method:"adjacent-scene-order-comparison",sceneId,options,coverage:review.coverage,limitations:[...limitations,"Endret manusrekkefølge er ikke nødvendigvis endret kronologisk handling."]};
 }
 const findings=[...review.findings,...(review.characterContinuity.findings||[])],topics=[];
 for(const f of findings){
  const r=Object.hasOwn(recipes,f.kind)?recipes[f.kind]:null;
  if(!r)continue;
  const sceneIds=[...new Set((f.evidence||[]).map(e=>e.sceneId).filter(Boolean))];
  if(sceneId&&!sceneIds.includes(sceneId))continue;
  topics.push({kind:f.kind,certainty:f.certainty,evidence:f.evidence,question:f.question,affected:contextFor(review,sceneIds),options:r.map(([id,title,tradeoff,check])=>({id,title,tradeoff,check,requiresReview:true}))});
 }
 if(sceneId&&!review.timeline.some(s=>s.sceneId===sceneId))return {status:"clarify",readOnly:true,message:"Velg en registrert scene."};
 return {status:"review",readOnly:true,method:"evidence-linked-creative-alternatives",topics,coverage:review.coverage,limitations};
}

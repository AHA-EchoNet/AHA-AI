import {filmJournalCommand} from "./film-revision-journal.mjs";
import {filmRevisionCommand,REVISION_AREAS} from "./film-revision-plan.mjs";
import {filmAlternativesCommand} from "./film-creative-alternatives.mjs";
import {filmStructureCommand} from "./film-structure-review.mjs";
import {characterContinuityCommand} from "./film-character-continuity.mjs";
import {characterDynamicsCommand} from "./film-character-dynamics.mjs";
import {dialogueDramaturgyCommand} from "./film-dialogue-dramaturgy.mjs";
import {parseSceneTeamCommand} from "./film-scene-team.mjs";
import {isScenePerformanceCommand} from "./film-scene-performance.mjs";
// Deterministic language router, not a general language model. Host supplies authenticated project context.
export function createFilmLanguage({read,authorize,workspace,adapters,copy}){
 if([read,authorize,copy,workspace?.preview,workspace?.propose].some(f=>typeof f!=='function'))throw Error('missing dependencies');
 const keys={director:'director-cue',camera:'camera-shots',lighting:'lighting-shots',sound:'sound-mix',script:'script-scene',editing:'editing-timeline',post:'post-decision',mentor:'mentor:read'};
 const prefixes={regi:'director',kamera:'camera',lys:'lighting',lyd:'sound',manus:'script',klipp:'editing',postproduksjon:'post',mentor:'mentor'};
 const live=new Set(['director','camera','lighting','sound']);
 const aliases={
  'skuespilleren beveger seg for mye':['director','stå stille','Gjelder den aktive skuespilleren i valgt klipp.'],
  'skuespilleren skal være mer tilbakeholden':['director','spill mer tilbakeholdent'],
  'lyset er for sterkt':['lighting','gjør bildet mørkere','Eksponeringen senkes; hovedlyset endres ikke.'],
  'bildet er for mørkt':['lighting','gjør bildet lysere'],
  'skyggene er for harde':['lighting','gjør lyset mykere'],
  'atmosfæren er for høy':['sound','demp atmosfæren'],
  'dialogen drukner i bakgrunnslyden':['sound','gi dialogen mer plass'],
  'klippet varer for lenge':['editing','gjør klippet kortere'],
  'manuset går for fort':['script','senk tempoet'],
  'kameraet kommer for tett på':['camera',null,'Øker startavstanden; utsnittet må vurderes i avspilling.']
 };
 const patterns=[
  ['director',/^(?:spill (?:mer |nøytralt)|vis (?:nervøsitet|sinne|usikkerhet)|lytt aktivt|vær rolig og åpen|stå stille|vink|skap avstand mellom skuespillerne|la skuespillerne stå i konfrontasjon|bruk samtaleposisjon)/u],
  ['camera',/^(?:følg (?:motivet|skuespiller)|lås kameraet|bruk (?:panorering|sidekjøring|buekjøring|totalbilde|nærbilde|\d+ mm)|kjør (?:forsiktig )?(?:inn|ut)|sett kamera(?:vinkelen|avstanden)|hev kameraet|senk kameraet)/u],
  ['lighting',/^(?:bruk (?:varmt|kaldt|mykt|originalt) fargeuttrykk|bruk sort-hvitt|gjør (?:lyset|bildet)|fjern utfyllingslyset|øk (?:det reflekterte lyset|hovedlyset|utfyllingslyset)|demp utfyllingslyset|sett (?:hovedlyset|utfyllingslyset|reflektert lys|mykheten|eksponeringen))/u],
  ['sound',/^(?:(?:sett|demp helt|slå på|demp|øk) (?:romlyden|atmosfæren|pulsen|musikken|lydeffekten|hovedvolumet|dialog [ab])|gi dialogen mer plass)/u],
  ['script',/^(?:senk tempoet|øk tempoet|gjør scenen langsommere|øk konfliktnivået|demp konfliktnivået|øk den emosjonelle vekten)/u],
  ['editing',/^(?:gjør klippet (?:kortere|lengre)|trim starten|forleng starten|flytt klippet (?:frem|tilbake)|(?:forkort|forleng) klippet med)/u],
  ['post',/^(?:behold lange tagninger|stram opp andre akt|bruk montasje|gjør dialogen tydeligere|bruk stillhet for spenning|bruk mindre filmmusikk|bruk tilbakevendende musikalsk motiv|bruk naturlige farger|gi filmen et kaldere urbant uttrykk|bruk noir-kontrast)/u]
 ];
 const protect={'behold dialogen':['dialogue'],'behold replikkene':['dialogue'],'behold kameraet':['camera'],'behold lyssettingen':['lighting'],'behold lydinnstillingene':['sound'],'behold skuespillerinstruksjonene':['director'],'behold klippene':['editing'],'behold manuset':['script']};
 const goals=new Set(['jeg synes scenen virker kunstig','jeg ønsker et mer realistisk uttrykk','jeg ønsker et mer naturlig uttrykk']);
 const norm=t=>t.normalize('NFC').trim().toLocaleLowerCase('nb-NO').replace(/\s+/gu,' ').replace(/[.!?]$/u,'');
 const clarify=(message,extra={})=>({status:'clarify',message,...extra});
 function classify(text){
  const t=norm(text);
  if(Object.hasOwn(protect,t))return {constraint:protect[t][0]};
  if(goals.has(t))return {goal:t};
  const p=t.match(/^(regi|kamera|lys|lyd|manus|klipp|postproduksjon|mentor):\s*(.+)$/u);
  if(p)return {specialist:prefixes[p[1]],command:p[2],original:t};
  if(Object.hasOwn(aliases,t)){const [specialist,command,note]=aliases[t];return {specialist,command,note,original:t};}
  const match=patterns.filter(([,re])=>re.test(t));
  return match.length===1?{specialist:match[0][0],command:t,original:t}:null;
 }
 function interpret({actor,project,revision,text,index,role,sceneId,clipId}){
  if(typeof actor!=='string'||!actor||typeof project!=='string'||!project)throw Error('invalid identity');
  const context={world:'film',project};
  if(authorize(actor,'film:workspace',context)!==true)throw Error('forbidden');
  if(typeof text!=='string'||!text.trim()||text.length>1200||!Number.isSafeInteger(revision)||revision<0)return clarify('Velg prosjekt og en konkret instruksjon.');
  if(filmJournalCommand(text)){
   const mode=filmJournalCommand(text);
   for(const key of ['film:analysis:read',...REVISION_AREAS.map(area=>'film:analysis:'+area),'film:revision-history:read',...(['baseline','checkpoint'].includes(mode)?['film:revision-history:write']:[])])if(authorize(actor,key,context)!==true)throw Error('forbidden specialist');
   return workspace.propose({actor,project,revision,specialist:'film-revision-journal',text});
  }
  if(filmRevisionCommand(text)){
   for(const key of ['film:analysis:read',...REVISION_AREAS.map(area=>'film:analysis:'+area)])if(authorize(actor,key,context)!==true)throw Error('forbidden specialist');
   return workspace.propose({actor,project,revision,specialist:'film-revision-plan',text});
  }
  if(filmAlternativesCommand(text)){
   for(const key of ['film:analysis:read','film:analysis:script','film:analysis:director'])if(authorize(actor,key,context)!==true)throw Error('forbidden specialist');
   return workspace.propose({actor,project,revision,specialist:'film-alternatives',text,sceneId});
  }
  if(filmStructureCommand(text)){
   for(const key of ['film:analysis:read','film:analysis:script','film:analysis:director'])if(authorize(actor,key,context)!==true)throw Error('forbidden specialist');
   return workspace.propose({actor,project,revision,specialist:'film-structure',text});
  }
  if(characterContinuityCommand(text)){
   for(const key of ['film:analysis:read','film:analysis:script','film:analysis:director'])if(authorize(actor,key,context)!==true)throw Error('forbidden specialist');
   return workspace.propose({actor,project,revision,specialist:'character-continuity',text});
  }
  if(characterDynamicsCommand(text)){
   for(const key of ['film:analysis:read','film:analysis:script'])if(authorize(actor,key,context)!==true)throw Error('forbidden specialist');
   return workspace.propose({actor,project,revision,specialist:'character-dynamics',text});
  }
  const dramaturgy=dialogueDramaturgyCommand(text);
  if(dramaturgy){
   for(const key of ['film:analysis:read','film:analysis:script',...(dramaturgy==='proposal'?['film:director-cue']:[])])if(authorize(actor,key,context)!==true)throw Error('forbidden specialist');
   return workspace.propose({actor,project,revision,specialist:'dialogue-dramaturgy',text});
  }
  const sceneTeam=parseSceneTeamCommand(text);
  if(sceneTeam){
   if(sceneTeam.status!=='request')return sceneTeam;
   for(const k of ['director','camera','lighting'])if(!sceneTeam.preserve.includes(k)&&authorize(actor,'film:'+keys[k],context)!==true)throw Error('forbidden specialist');
   return workspace.propose({actor,project,revision,specialist:'scene-team',text});
  }
  if(isScenePerformanceCommand(text)){
   if(authorize(actor,'film:director-cue',context)!==true)throw Error('forbidden specialist');
   return workspace.propose({actor,project,revision,specialist:'scene-performance',text});
  }
  // Preserve known commands containing "og"; split other clauses only at explicit separators.
  const clean=text.normalize('NFC').replace(/vær rolig og åpen/giu,'vær rolig & åpen').replace(/skap en kjølig og distansert stemning/giu,'skap en kjølig & distansert stemning');
  const pieces=clean.split(/(?:[;\n]+|[.!?](?=\s|$)|,\s+(?=\p{L})|\s+og\s+(?=\p{L}))/u).map(t=>t.replace(/&/g,'og').trim()).filter(Boolean);
  if(pieces.length>12)return clarify('Del instruksjonen i færre punkter.');
  const requests=[],constraints=[],intent=[];
  for(const part of pieces){
   const item=classify(part);
   if(!item)return clarify('Jeg forstår ikke hele instruksjonen. Ingen endringer er foreslått.',{unresolved:part});
   if(item.constraint)constraints.push(item.constraint);else if(item.goal)intent.push(item.goal);else requests.push(item);
  }
  if(!requests.length)return clarify('Beskriv en konkret endring.',{intent});
  const used=new Set();
  for(const r of requests){
   if(used.has(r.specialist))return clarify('Flere instruksjoner til samme assistent må avklares separat.',{specialist:r.specialist});
   used.add(r.specialist);
   if(constraints.includes(r.specialist))return clarify('Instruksjonen strider mot en bevaringsregel.',{specialist:r.specialist});
   if(authorize(actor,'film:'+keys[r.specialist],context)!==true)throw Error('forbidden specialist');
  }
  if(requests.length>1&&requests.some(r=>!live.has(r.specialist)))return clarify('Manus, klipp, postproduksjon og mentor behandles separat fra sammensatte innspillingsendringer.');
  if(requests[0].specialist==='mentor')return workspace.propose({actor,project,revision,specialist:'mentor',text:requests[0].command});
  const snapshot=copy(read(context));if(snapshot?.revision!==revision||!snapshot.state)throw Error('stale context');
  const state=snapshot.state,steps=[],interpretations=[];
  for(const r of requests){
   let command=r.command;
   if(command===null&&r.original==='kameraet kommer for tett på'){
    const d=state.scene?.lines?.[index]?.cameraSetup?.distance;
    if(!Number.isFinite(d)||d<.8||d>5.5)return clarify('Velg et klipp med gyldig kameraavstand.');
    command='sett kameraavstanden til '+Math.min(5.5,Math.round((d+.4)*100)/100)+' meter';
   }
   const a=adapters?.[r.specialist];if(typeof a?.propose!=='function')throw Error('missing specialist');
   let p;try{p=a.propose({state:copy(state),scene:copy(state.scene),plan:copy(state.plan),index,role,sceneId,clipId,text:command,revision});}catch(e){return clarify('Instruksjonen kan ikke behandles i valgt verksted.',{specialist:r.specialist});}
   if(p?.status==='no-change'){interpretations.push({specialist:r.specialist,command,status:'no-change',note:r.note});continue;}
   if(p?.status!=='proposal'||p.action!==keys[r.specialist]||p.expectedRevision!==revision)return clarify('Instruksjonen trenger avklaring.',{specialist:r.specialist,unresolved:r.original,detail:p?.message});
   steps.push({specialist:r.specialist,args:copy(p.args)});interpretations.push({specialist:r.specialist,command,status:'proposal',note:r.note});
  }
  if(!steps.length)return {status:'no-change',interpretations,constraints,intent};
  const p=workspace.preview({actor,project,revision,steps});
  return {...p,interpretations,constraints:[...new Set(constraints)],intent,languageMode:'bounded-norwegian',message:'Forslag til innstillinger. Ingen endring er gjennomført.'};
 }
 return {interpret};
}

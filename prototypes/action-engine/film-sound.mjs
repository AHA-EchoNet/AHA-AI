// FilmWork PR 1103 sound contracts. recordings is metadata only, not AudioBuffers. Host owns playback, persistence, authorization and revision validation.
export function createSoundAssistant({tracks,gains,copy}){
 if(!Array.isArray(tracks)||typeof gains!=='function'||typeof copy!=='function')throw Error('missing sound dependencies');
 const ids=new Set(tracks), names={room:'romlyd',pulse:'musikalsk puls',effect:'lydeffekt'};
 const aliases={'romlyden':'room','atmosfæren':'room','pulsen':'pulse','musikken':'pulse','lydeffekten':'effect','hovedvolumet':'master','dialog a':'A','dialog b':'B'};
 const isLevel=v=>typeof v==='number'&&Number.isFinite(v)&&v>=0&&v<=1;
 const has=(o,k)=>Object.hasOwn(o,k);
 const round=v=>Math.round(v*1000)/1000;
 function inspect(state){
  if(!state?.mix||!isLevel(state.mix.master)||!Number.isFinite(state.mix.cue)||state.mix.cue<0||state.mix.cue>480)throw Error('invalid mix');
  for(const k of ids){const t=state.mix[k];if(!t||!isLevel(t.level)||typeof t.mute!=='boolean')throw Error('invalid track');}
 }
 function current(state,edit){
  if(!edit||typeof edit!=='object')throw Error('invalid edit');
  const {target,field,value}=edit;
  if(ids.has(target)){
   if(field==='level'&&!isLevel(value)||field==='mute'&&typeof value!=='boolean'||!['level','mute'].includes(field))throw Error('invalid track adjustment');
   return state.mix[target][field];
  }
  if(target==='master'){
   if(field!=='level'||!isLevel(value))throw Error('invalid master level');
   return state.mix.master;
  }
  if(target==='cue'){
   if(field!=='seconds'||typeof value!=='number'||!Number.isFinite(value)||value<0||value>480||!Number.isFinite(state.duration)||state.duration<=0||value>=state.duration)throw Error('cue outside timeline');
   return state.mix.cue;
  }
  if(target==='A'||target==='B'){
   const rec=state.recordings?.[target];
   if(!rec||rec.available!==true||!isLevel(rec.level)||typeof rec.mute!=='boolean')throw Error('recorded dialogue unavailable');
   if(field==='level'&&!isLevel(value)||field==='mute'&&typeof value!=='boolean'||!['level','mute'].includes(field))throw Error('invalid dialogue adjustment');
   return rec[field];
  }
  throw Error('unknown sound target');
 }
 function prepare(state,edits){
  inspect(state);
  if(!Array.isArray(edits)||!edits.length||edits.length>12)throw Error('invalid edits');
  const keys=new Set(),changes=[];
  for(const e of edits){
   const before=current(state,e),key=e.target+':'+e.field;
   if(keys.has(key))throw Error('duplicate sound adjustment');keys.add(key);
   if(before!==e.value)changes.push({target:e.target,field:e.field,before,after:e.value});
  }
  return changes;
 }
 function applyChanges(state,changes){
  const next={...state,mix:copy(state.mix),...(state.recordings?{recordings:copy(state.recordings)}:{})};
  for(const c of changes){
   if(c.target==='master')next.mix.master=c.after;
   else if(c.target==='cue')next.mix.cue=c.after;
   else if(ids.has(c.target))next.mix[c.target][c.field]=c.after;
   else next.recordings[c.target][c.field]=c.after;
  }
  return next;
 }
 function preview({state,edits,revision}){
  if(!Number.isSafeInteger(revision)||revision<0)return {status:'clarify',message:'Oppdater prosjektet først.'};
  try{
   const changes=prepare(state,edits);
   if(!changes.length)return {status:'no-change'};
   const next=applyChanges(state,changes);
   return {status:'proposal',action:'sound-mix',args:{edits:copy(edits)},expectedRevision:revision,changes,scope:'mix-metadata-only',busGainsBefore:gains(copy(state.mix)),busGainsAfter:gains(copy(next.mix)),caveat:'Busstyrke er ikke målt lydstyrke. Kontroller avspillingen. Musikken i denne piloten er en syntetisk puls; dialog gjelder bare tilgjengelige opptak.'};
  }catch(e){return {status:'clarify',message:e.message};}
 }
 function propose({state,text,revision}){
  if(typeof text!=='string'||text.length>250)return {status:'clarify'};
  const t=text.normalize('NFC').trim().toLocaleLowerCase('nb-NO').replace(/\s+/gu,' ').replace(/[.!]$/u,'');
  try{
   inspect(state);
   const edits=[];
   const level=t.match(/^sett (romlyden|atmosfæren|pulsen|musikken|lydeffekten|hovedvolumet|dialog a|dialog b) til (\d+(?:[,.]\d+)?) prosent$/u);
   const mute=t.match(/^(demp helt|slå på) (romlyden|atmosfæren|pulsen|musikken|lydeffekten|dialog a|dialog b)$/u);
   const relative=t.match(/^(demp|øk) (romlyden|atmosfæren|pulsen|musikken|lydeffekten|hovedvolumet|dialog a|dialog b)$/u);
   const cue=t.match(/^sett lydeffekten ved (\d+(?:[,.]\d+)?) sekunder?$/u);
   if(level)edits.push({target:aliases[level[1]],field:'level',value:Number(level[2].replace(',','.'))/100});
   else if(mute)edits.push({target:aliases[mute[2]],field:'mute',value:mute[1]==='demp helt'});
   else if(relative){
    const target=aliases[relative[2]],before=current(state,{target,field:'level',value:0});
    edits.push({target,field:'level',value:round(Math.max(0,Math.min(1,before+(relative[1]==='demp'?-.1:.1))))});
   }else if(cue)edits.push({target:'cue',field:'seconds',value:Number(cue[1].replace(',','.'))});
   else if(t==='gi dialogen mer plass'){
    if(!['A','B'].some(k=>state.recordings?.[k]?.available===true))throw Error('recorded dialogue unavailable');
    for(const k of ['room','pulse','effect'])if(ids.has(k)&&!state.mix[k].mute)edits.push({target:k,field:'level',value:round(Math.max(0,state.mix[k].level-.15))});
    if(!edits.length)return {status:'no-change'};
   }else return {status:'clarify',message:'Velg en konkret lydjustering. Stemmeopptak, EQ, komprimering og nye musikkspor støttes ikke av denne adapteren.'};
   return preview({state,edits,revision});
  }catch(e){return {status:'clarify',message:e.message};}
 }
 function apply(state,args){
  const changes=prepare(state,args?.edits);
  if(!changes.length)throw Error('no change');
  return {state:applyChanges(state,changes),explanation:changes.map(c=>`${names[c.target]||c.target} ${c.field}: ${c.before} → ${c.after}`).join('; ')+'. Lydfiler, klipp og leppesynkronisering er ikke redigert.'};
 }
 return {propose,preview,actions:{'film:sound-mix':apply}};
}

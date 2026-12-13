// RC20: alternative production directions, not objective quality scores.
export function createMusicStudioRC20(base){
 const profiles=[
 {id:'warm',name:'Varm og organisk',command:'Lag varm og organisk miks',description:'Mykere diskant og moderat rom på melodispor.'},
 {id:'clear',name:'Klar og detaljert',command:'Lag klar og detaljert miks',description:'Mer plass i nedre frekvenser og mindre romklang.'},
 {id:'dark',name:'Mørk og atmosfærisk',command:'Lag mørk og atmosfærisk miks',description:'Mørkere klang, lengre romfølelse og dempet slagverk.'},
 {id:'club',name:'Energisk klubbmiks',command:'Lag energisk klubbmiks',description:'Fremhevet rytmeseksjon og mindre rom i bassområdet.'},
 {id:'minimal',name:'Minimalistisk miks',command:'Lag minimalistisk miks',description:'Tørrere produksjon med mindre fremtredende støttespor.'}
 ];
 const clone=x=>JSON.parse(JSON.stringify(x));
 const clamp=(v,l,h)=>Math.max(l,Math.min(h,v));
 function plan(state,id){
  base.actions['music:studio'](state,{type:'tempo',bpm:state.bpm});
  const profile=profiles.find(p=>p.id===id);if(!profile)throw Error('unknown mix style');
  if(state.tracks.some(t=>t.solo===true))throw Error('Slå av solo før du foreslår en helhetlig miks.');
  const audible=base.audibleTracks(state);
  const changes=[];
  for(const t of audible){
   const fx=base.effects(t),drum=['kick','snare','hat','perc'].includes(t.instrument),low=['kick','bass'].includes(t.instrument),support=['pad','keys','perc'].includes(t.instrument),melody=['pad','keys','lead'].includes(t.instrument);
   const set=(field,value)=>{const old=field==='gainDb'?t.gainDb:fx[field];if(value!==old)changes.push({trackId:t.id,field,value});};
   const eq=(field,delta)=>set(field,clamp(fx[field]+delta,-12,12));
   const gain=delta=>set('gainDb',clamp(t.gainDb+delta,Math.min(t.gainDb,-59.5),0));
   const room=delta=>set('reverb',clamp(fx.reverb+delta,0,100));
   if(id==='warm'){eq('highDb',-2);if(melody){eq('midDb',1);room(8);}if(low)eq('lowDb',1);}
   if(id==='clear'){if(melody){eq('lowDb',-3);eq('highDb',2);room(-10);}if(t.instrument==='hat')eq('highDb',1);if(low)room(-8);}
   if(id==='dark'){eq('highDb',-4);if(melody){room(18);set('delay',clamp(fx.delay+8,0,70));}if(drum&&!low)gain(-2);}
   if(id==='club'){if(low){gain(2);room(-15);}else if(drum){gain(1);eq('highDb',1);}if(melody){eq('lowDb',-3);room(-8);}}
   if(id==='minimal'){room(-20);set('delay',clamp(fx.delay-15,0,70));if(support)gain(-4);if(melody)eq('lowDb',-2);}
  }
  if(changes.length>128)throw Error('mix variant change limit');
  return {profile,changes};
 }
 function action(state,args){
  if(args?.type!=='mix-style')return base.actions['music:studio'](state,args);
  const p=plan(state,args.style);let next=clone(state),lines=[p.profile.name+': '+p.profile.description,'Noter, rytmer, tempo, struktur, instrumenter, mute, solo og automatisering beholdes.'];
  for(let i=0;i<p.changes.length;i+=12){const r=base.actions['music:studio'](next,{type:'mix-batch',changes:p.changes.slice(i,i+12)});next=r.state;lines.push(r.explanation);}
  return {state:next,explanation:lines.join('\n')};
 }
 function propose({text,snapshot}){
  if(typeof text!=='string'||text.length>500||!Number.isSafeInteger(snapshot?.revision)||snapshot.revision<0)return {status:'clarify'};
  const normalized=text.normalize('NFC').toLowerCase().trim().replace(/\s+/g,' ').replace(/[.!?]$/,'');
  const p=profiles.find(p=>p.command.toLowerCase()===normalized);if(!p)return base.propose({text,snapshot});
  try{const args={type:'mix-style',style:p.id};const r=action(snapshot.state,args);return JSON.stringify(r.state)===JSON.stringify(snapshot.state)?{status:'no-change',message:'Ingen passende endring i denne miksen.'}:{status:'proposal',action:'studio',args,expectedRevision:snapshot.revision,explanation:r.explanation};}catch(e){return {status:'clarify',message:e.message};}
 }
 return {...base,actions:{'music:studio':action},propose,mixStyles:()=>clone(profiles)};
}

export function createMusicStudioRC16(base){
 const copy=x=>JSON.parse(JSON.stringify(x));
 const goals=[
  {id:'bass-balance',label:'Balanser bassen',command:'Bassen er for dominerende'},
  {id:'drum-energy',label:'Mer energi i trommene',command:'Trommene mangler energi'},
  {id:'variation',label:'Mer rytmisk variasjon',command:'Musikken høres monoton ut'},
  {id:'atmosphere',label:'Mer atmosfære',command:'Jeg vil ha mer atmosfære'},
  {id:'chorus-lift',label:'Løft refrenget',command:'Refrenget må løfte seg'},
  {id:'clarity',label:'Mer plass i lydbildet',command:'Lydbildet er grøtete'}
 ];
 const drums=['kick','snare','hat','perc'];
 const melodic=['bass','pad','lead','keys'];
 const normalize=s=>s.normalize('NFC').toLowerCase().trim().replace(/\s+/g,' ').replace(/[.!?]$/,'');
 function inspect(state){
  base.actions['music:studio'](state,{type:'tempo',bpm:state.bpm});
  const bars=state.bars??1,audible=base.audibleTracks(state);
  const sounding=audible.filter(t=>drums.includes(t.instrument)?Array.from({length:bars},(_,i)=>base.stepsFor(t,i+1)).some(steps=>steps.some(Boolean)):(t.notes??[]).length>0);
  const stats=sounding.map(t=>({id:t.id,instrument:t.instrument,gainDb:t.gainDb,lowDb:base.effects(t).lowDb,reverb:base.effects(t).reverb,notes:t.notes?.length??0,hits:drums.includes(t.instrument)?Array.from({length:bars},(_,i)=>base.stepsFor(t,i+1).reduce((a,b)=>a+b,0)).reduce((a,b)=>a+b,0):0}));
  const varied=sounding.filter(t=>drums.includes(t.instrument)&&Array.from({length:bars},(_,i)=>JSON.stringify(base.stepsFor(t,i+1))).some((v,i,a)=>i>0&&v!==a[0])).map(t=>t.id);
  return {bars,bpm:state.bpm,tracks:state.tracks.length,audibleTracks:audible.length,soundingTracks:stats,variationTracks:varied,chorusBars:(state.sections??[]).flatMap((s,i)=>s==='refreng'?[i+1]:[]),soloActive:state.tracks.some(t=>t.solo===true),basis:'prosjektdata',limitation:'Vurderer noter, rytmer og innstillinger, ikke opptak, faktisk frekvensbalanse eller musikalsk kvalitet.'};
 }
 function plan(state,goal){
  const analysis=inspect(state),tracks=state.tracks.filter(t=>analysis.soundingTracks.some(s=>s.id===t.id));
  const find=i=>{const found=tracks.filter(t=>t.instrument===i);return found.length===1?found[0]:null};
  const actions=[],evidence=[],notes=[];
  const gain=(t,v)=>{if(t&&v!==t.gainDb)actions.push({type:'gain',trackId:t.id,gainDb:v});};
  const mix=(t,field,value)=>{if(t&&base.effects(t)[field]!==value)actions.push({type:'mix-batch',changes:[{trackId:t.id,field,value}]});};
  const addStep=(t,bar,step)=>{if(t&&!base.stepsFor(t,bar)[step-1])actions.push({type:'toggle-drum',trackId:t.id,bar,step});};
  if(analysis.soloActive)return {actions,evidence:['Solo er aktiv.'],notes:['Slå av solo før helhetsvurdering.']};
  if(goal==='bass-balance'){
   const bass=find('bass');
   if(!bass)return {actions,evidence:['Ingen entydig hørbar basslinje.'],notes:['Legg til en basslinje eller aktiver bassporet først.']};
   evidence.push(`Bass: ${bass.gainDb} dB, bass-EQ: ${base.effects(bass).lowDb} dB.`);
   gain(bass,Math.max(-36,bass.gainDb-3)<bass.gainDb?Math.max(-36,bass.gainDb-3):bass.gainDb);
   if(base.effects(bass).lowDb>-3)mix(bass,'lowDb',Math.max(-3,base.effects(bass).lowDb-2));
   notes.push('Prøv litt mindre nivå og bass-EQ. Lytt før du godkjenner; innstillingene alene viser ikke om bassen faktisk dominerer.');
  }else if(goal==='drum-energy'){
   const hat=find('hat'),snare=find('snare');
   if(hat){evidence.push(`Hi-hat: ${analysis.soundingTracks.find(t=>t.id===hat.id).hits} slag over ${analysis.bars} takter.`);gain(hat,Math.min(-6,hat.gainDb+2)>hat.gainDb?Math.min(-6,hat.gainDb+2):hat.gainDb);for(const bar of [...new Set([1,analysis.bars])])addStep(hat,bar,16);}
   if(snare){gain(snare,Math.min(-6,snare.gainDb+1)>snare.gainDb?Math.min(-6,snare.gainDb+1):snare.gainDb);evidence.push(`Skarptromme: ${snare.gainDb} dB.`);}
   notes.push('Litt mer slagverk og ekstra hi-hat ved overganger; tempo og melodier beholdes.');
  }else if(goal==='variation'){
   if(analysis.bars<2)return {actions,evidence:['Arrangementet består av én takt.'],notes:['Utvid arrangementet til minst to takter først.']};
   const hat=find('hat'),snare=find('snare');
   evidence.push(`${analysis.variationTracks.length} rytmespor har variasjoner mellom taktene.`);
   for(let bar=4;bar<=analysis.bars;bar+=4){addStep(hat,bar,16);addStep(snare,bar,15);}
   if(analysis.bars<4){addStep(hat,analysis.bars,16);addStep(snare,analysis.bars,15);}
   notes.push('Legger bare til manglende slag ved slutten av fraser. Eksisterende slag og noter beholdes.');
  }else if(goal==='atmosphere'){
   const pad=find('pad');
   if(!pad)return {actions,evidence:['Ingen hørbar pad med noter.'],notes:['Lag en akkordprogresjon før du justerer atmosfæren.']};
   const fx=base.effects(pad),synth=base.synth(pad);
   evidence.push(`Pad: romklang ${fx.reverb} %, release ${synth.release} ms.`);
   if(fx.reverb<65)mix(pad,'reverb',Math.min(65,fx.reverb+15));
   if(synth.release<1200)actions.push({type:'synth',trackId:pad.id,patch:{release:Math.min(1200,synth.release+250)}});
   notes.push('Mer rom og lengre avslutning, uten å erstatte akkordene.');
  }else if(goal==='chorus-lift'){
   if(!analysis.chorusBars.length)return {actions,evidence:['Ingen takter er merket refreng.'],notes:['Merk først hvilke takter som er refrenget.']};
   const hat=find('hat'),snare=find('snare');
   evidence.push('Refreng: takt '+analysis.chorusBars.join(', ')+'.');
   for(const bar of analysis.chorusBars){addStep(hat,bar,4);addStep(hat,bar,12);if(bar===analysis.chorusBars.at(-1))addStep(snare,bar,16);}
   notes.push('Øker rytmisk tetthet bare i refrenget; vers og melodier beholdes.');
  }else if(goal==='clarity'){
   const targets=tracks.filter(t=>['pad','lead','keys'].includes(t.instrument));
   for(const t of targets){const fx=base.effects(t);evidence.push(`${t.id}: bass-EQ ${fx.lowDb} dB, romklang ${fx.reverb} %.`);if(fx.lowDb>-6)mix(t,'lowDb',Math.max(-6,fx.lowDb-3));if(fx.reverb>35)mix(t,'reverb',Math.max(35,fx.reverb-10));}
   notes.push('Forsiktig reduksjon av bassområdet på melodispor og eventuell kraftig romklang. Dette er et forslag, ikke en målt diagnose.');
  }else throw Error('unknown production goal');
  if(!actions.length)notes.push('Ingen passende endring innenfor disse grensene.');
  return {actions,evidence,notes};
 }
 function action(state,args){
  if(args?.type!=='produce')return base.actions['music:studio'](state,args);
  if(!goals.some(g=>g.id===args.goal))throw Error('unknown production goal');
  const p=plan(state,args.goal);if(!p.actions.length)throw Error(p.notes.join(' '));
  if(p.actions.length>40)throw Error('production change limit');
  let next=copy(state);const details=[];
  for(const a of p.actions){const r=base.actions['music:studio'](next,a);next=r.state;details.push(r.explanation);}
  return {state:next,explanation:[...p.evidence,...p.notes,'Konkrete endringer:',...details].join('\n')};
 }
 function propose({text,snapshot}){
  if(typeof text!=='string'||text.length>500||!Number.isSafeInteger(snapshot?.revision)||snapshot.revision<0)return {status:'clarify'};
  const goal=goals.find(g=>normalize(g.command)===normalize(text));
  if(!goal)return base.propose({text,snapshot});
  try{const p=plan(snapshot.state,goal.id);if(!p.actions.length)return {status:'clarify',message:p.notes.join(' ')};
   const args={type:'produce',goal:goal.id},r=action(snapshot.state,args);
   return {status:'proposal',action:'studio',args,expectedRevision:snapshot.revision,explanation:r.explanation};
  }catch(e){return {status:'clarify',message:e.message};}
 }
 function analyze(state){const analysis=inspect(state);return {...analysis,suggestions:goals.map(g=>{const p=plan(state,g.id);return {...g,available:p.actions.length>0,changes:p.actions.length,evidence:p.evidence,notes:p.notes};})};}
 return {...base,propose,actions:{'music:studio':action},analyze,productionGoals:()=>copy(goals)};
}

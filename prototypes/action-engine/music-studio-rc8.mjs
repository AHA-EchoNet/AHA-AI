// RC8 manual editing through the same studio action.
export function createMusicStudioRC8(base){
 const copy=x=>JSON.parse(JSON.stringify(x));
 const drums={basstrommen:'kick',skarptrommen:'snare','hi-haten':'hat',perkusjonen:'perc'};
 const melodic={bassen:'bass',paden:'pad','lead-synthen':'lead',pianoet:'keys'};
 function action(state,args){
  if(!['toggle-drum','toggle-note'].includes(args?.type))return base.actions['music:studio'](state,args);
  base.actions['music:studio'](state,{type:'tempo',bpm:state.bpm});
  const next=copy(state),t=next.tracks.find(t=>t.id===args.trackId),bars=next.bars??1;
  if(!t)throw Error('unknown track');
  if(args.type==='toggle-drum'){
   if(!Object.values(drums).includes(t.instrument)||!Number.isInteger(args.bar)||args.bar<1||args.bar>bars||!Number.isInteger(args.step)||args.step<1||args.step>16)throw Error('invalid drum cell');
   const steps=[...base.stepsFor(t,args.bar)];steps[args.step-1]=1-steps[args.step-1];
   t.variations={...t.variations,[args.bar]:steps};
   base.actions['music:studio'](next,{type:'tempo',bpm:next.bpm});
   return {state:next,explanation:`${t.id}: takt ${args.bar}, trinn ${args.step} ${steps[args.step-1]?'på':'av'}.`};
  }
  if(!Object.values(melodic).includes(t.instrument)||!Number.isInteger(args.pitch)||args.pitch<24||args.pitch>96||!Number.isInteger(args.step)||args.step<1||args.step>bars*16||!Number.isInteger(args.length)||args.length<1||args.length>16)throw Error('invalid note cell');
  const start=args.step-1,notes=t.notes??[],hits=notes.filter(n=>n.pitch===args.pitch&&n.step<=start&&start<n.step+n.length);
  if(hits.length>1)throw Error('ambiguous overlapping notes');
  let updated;
  if(hits.length===1)updated=notes.filter(n=>n!==hits[0]);
  else{
   if(start+args.length>bars*16||notes.some(n=>n.pitch===args.pitch&&n.step<start+args.length&&start<n.step+n.length))throw Error('note overlaps or exceeds arrangement');
   updated=[...notes,{pitch:args.pitch,step:start,length:args.length,velocity:.75}];
  }
  const r=base.actions['music:studio'](next,{type:'notes',trackId:t.id,notes:updated});
  return {state:r.state,explanation:`${t.id}: MIDI-tone ${args.pitch} ved trinn ${args.step} ${hits.length?'fjernet':'lagt til'}.`};
 }
 function propose({text,snapshot}){
  if(typeof text!=='string'||text.length>500||!Number.isSafeInteger(snapshot?.revision)||snapshot.revision<0)return {status:'clarify'};
  const s=text.normalize('NFC').toLowerCase().trim().replace(/\s+/g,' ').replace(/[.!]$/,'');
  let m,args,alias;
  if((m=s.match(/^veksle (basstrommen|skarptrommen|hi-haten|perkusjonen) i takt (\d+) trinn (\d+)$/))){alias=drums[m[1]];args={type:'toggle-drum',bar:Number(m[2]),step:Number(m[3])};}
  else if((m=s.match(/^veksle tone (\d+) på (bassen|paden|lead-synthen|pianoet) ved trinn (\d+) lengde (\d+)$/))){alias=melodic[m[2]];args={type:'toggle-note',pitch:Number(m[1]),step:Number(m[3]),length:Number(m[4])};}
  else return base.propose({text,snapshot});
  try{
   const matches=snapshot.state.tracks.filter(t=>t.instrument===alias);if(matches.length!==1)throw Error('ambiguous track');
   args.trackId=matches[0].id;const result=action(snapshot.state,args);
   return {status:'proposal',action:'studio',args,expectedRevision:snapshot.revision,explanation:result.explanation};
  }catch(e){return {status:'clarify',message:e.message};}
 }
 return {...base,propose,actions:{'music:studio':action}};
}

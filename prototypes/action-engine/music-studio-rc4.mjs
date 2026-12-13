// RC4 composition and project-file extension.
export function createMusicStudioRC4(base,{maxBars=8}={}){
 if(![8,16,64].includes(maxBars))throw Error('invalid arrangement limit');
 const clone=x=>JSON.parse(JSON.stringify(x));
 const roots={c:0,'c#':1,d:2,'d#':3,e:4,f:5,'f#':6,g:7,'g#':8,a:9,'a#':10,b:11};
 const sections=['intro','vers','refreng','breakdown','outro'];
 const instrumentFor={bassline:'bass',chords:'pad'};
 const allowedTracks=['kick','snare','hat','bass','pad','lead','keys','perc'];
 function validate(state){
  base.actions['music:studio'](state,{type:'tempo',bpm:state.bpm});
  const bars=state.bars??1;
  if(state.sections!==undefined&&(!Array.isArray(state.sections)||state.sections.length!==bars||state.sections.some(x=>!sections.includes(x))))throw Error('invalid sections');
  for(const t of state.tracks){
   if(t.variations!==undefined&&(!['kick','snare','hat','perc'].includes(t.instrument)||!t.variations||typeof t.variations!=='object'||Array.isArray(t.variations)||Object.entries(t.variations).some(([k,v])=>!/^[1-9][0-9]?$/.test(k)||Number(k)>maxBars||Number(k)>bars||!Array.isArray(v)||v.length!==16||v.some(n=>n!==0&&n!==1))))throw Error('invalid variations');
  }
 }
 function createProject(genre='house'){return {...base.createProject(genre),sections:['intro']};}
 function stepsFor(track,bar){return track.variations?.[String(bar)]??track.steps;}
 function action(state,args){
  validate(state);let next=clone(state),explanation;
  if(args?.type==='generate'){
   if(!Object.hasOwn(instrumentFor,args.kind)||!Object.hasOwn(roots,args.root)||!['major','minor'].includes(args.scale))throw Error('invalid composition');
   const instrument=instrumentFor[args.kind];
   if(!next.tracks.some(t=>t.instrument===instrument))next=base.actions['music:studio'](next,{type:'add-instrument',instrument}).state;
   const matches=next.tracks.filter(t=>t.instrument===instrument);if(matches.length!==1)throw Error('ambiguous composition track');
   const scale=args.scale==='minor'?[0,2,3,5,7,8,10]:[0,2,4,5,7,9,11];
   const order=args.scale==='minor'?[0,5,2,6]:[0,4,5,3];
   const notes=[],root=roots[args.root],bars=next.bars??1;
   for(let b=0;b<bars;b++){
    const degree=order[b%4],tone=i=>scale[i%7]+12*Math.floor(i/7);
    if(args.kind==='chords'){for(const offset of [0,2,4])notes.push({pitch:60+root+tone(degree+offset),step:b*16,length:16,velocity:.65});}
    else for(const [step,interval] of [[0,0],[6,0],[8,4],[12,0]])notes.push({pitch:36+root+tone(degree+interval),step:b*16+step,length:step===6?2:4,velocity:step===0?.85:.7});
   }
   next=base.actions['music:studio'](next,{type:'notes',trackId:matches[0].id,notes}).state;
   explanation=(args.kind==='chords'?'Akkordprogresjon':'Basslinje')+` i ${args.root.toUpperCase()} ${args.scale==='major'?'dur':'moll'}: ${notes.length} noter over ${bars} takter. Erstatter notene på ${instrument}-sporet.`;
  }else if(args?.type==='fill'){
   const t=next.tracks.find(t=>t.id===args.trackId);
   if(!t||!['kick','snare','hat','perc'].includes(t.instrument)||!Number.isInteger(args.bar)||args.bar<1||args.bar>(next.bars??1))throw Error('invalid fill');
   const steps=[...stepsFor(t,args.bar)];
   for(const i of (t.instrument==='kick'?[12,14]:[12,13,14,15]))steps[i]=1;
   if(JSON.stringify(steps)!==JSON.stringify(stepsFor(t,args.bar)))t.variations={...t.variations,[args.bar]:steps};
   explanation=`Trommefill på ${t.instrument} i takt ${args.bar}. Andre takter beholdes.`;
  }else if(args?.type==='section'){
   const bars=next.bars??1;
   if(!sections.includes(args.section)||!Number.isInteger(args.from)||!Number.isInteger(args.to)||args.from<1||args.to>bars||args.from>args.to)throw Error('invalid section range');
   next.sections=Array.from({length:bars},(_,i)=>next.sections?.[i]??'vers');for(let i=args.from-1;i<args.to;i++)next.sections[i]=args.section;
   explanation=`Takt ${args.from}–${args.to}: ${args.section}. Dette er strukturmarkører, ikke automatisk ny musikk.`;
  }else{
   if(args?.type==='bars'&&Number.isInteger(args.bars)&&next.tracks.some(t=>Object.keys(t.variations??{}).some(k=>Number(k)>args.bars)))throw Error('variations outside shortened arrangement');
   const result=base.actions['music:studio'](next,args);next=result.state;explanation=result.explanation;
   if(args?.type==='bars')next.sections=Array.from({length:next.bars},(_,i)=>state.sections?.[i]??'vers');
  }
  validate(next);return {state:next,explanation};
 }
 function propose({text,snapshot}){
  const clarify=()=>({status:'clarify',message:'Oppgi toneart, spor og takt. Eksempel: Lag basslinje i A moll.'});
  if(typeof text!=='string'||text.length>500||!Number.isSafeInteger(snapshot?.revision)||snapshot.revision<0)return clarify();
  try{validate(snapshot.state);}catch{return clarify();}
  const s=text.normalize('NFC').toLowerCase().trim().replace(/\s+/g,' ').replace(/[.!]$/,'');
  let m,args;
  if((m=s.match(/^lag (basslinje|akkordprogresjon) i ([a-g]#?) (dur|moll)$/)))args={type:'generate',kind:m[1]==='basslinje'?'bassline':'chords',root:m[2],scale:m[3]==='dur'?'major':'minor'};
  else if((m=s.match(/^lag trommefill på (basstrommen|skarptrommen|hi-haten|perkusjonen) i takt (\d+)$/))){
   const instrument=({basstrommen:'kick',skarptrommen:'snare','hi-haten':'hat',perkusjonen:'perc'})[m[1]];
   const tracks=snapshot.state.tracks.filter(t=>t.instrument===instrument);if(tracks.length!==1)return clarify();
   args={type:'fill',trackId:tracks[0].id,bar:Number(m[2])};
  }else if((m=s.match(/^merk takt (\d+)(?:-(\d+))? som (intro|vers|refreng|breakdown|outro)$/)))args={type:'section',from:Number(m[1]),to:Number(m[2]??m[1]),section:m[3]};
  else return base.propose({text,snapshot});
  try{const result=action(snapshot.state,args);return JSON.stringify(result.state)===JSON.stringify(snapshot.state)?{status:'no-change'}:{status:'proposal',action:'studio',args,expectedRevision:snapshot.revision,explanation:result.explanation};}catch{return clarify();}
 }
 function clean(s){
  const state={bpm:s.bpm,swing:s.swing,bars:s.bars??1,sections:[...(s.sections??Array(s.bars??1).fill('vers'))],tracks:s.tracks.map(t=>{
   if(!allowedTracks.includes(t.instrument)||typeof t.id!=='string'||t.id.length>100)throw Error('invalid track');
   const out={id:t.id,instrument:t.instrument,gainDb:t.gainDb,pan:t.pan,muted:t.muted,steps:[...t.steps]};
   if(t.notes!==undefined)out.notes=t.notes.map(({pitch,step,length,velocity})=>({pitch,step,length,velocity}));
   if(t.effects!==undefined)out.effects={...t.effects};
   if(t.variations!==undefined)out.variations=clone(t.variations);
   return out;
  })};
  validate(state);return state;
 }
 function serialize(state){validate(state);return JSON.stringify({schema:'aha-music-project',version:1,state:clean(state)});}
 function deserialize(raw){if(typeof raw!=='string'||raw.length>1000000)throw Error('invalid project file');const p=JSON.parse(raw);if(p?.schema!=='aha-music-project'||p.version!==1)throw Error('unsupported project file');validate(p.state);return clean(p.state);}
 return {...base,createProject,propose,actions:{'music:studio':action},stepsFor,serialize,deserialize};
}

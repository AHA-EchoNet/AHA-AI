// Standalone sequencer data prototype; no audio playback or live DAW integration.
export function createMusicStudio(){
 const instruments=[{id:'kick',name:'Basstromme',family:'drums'},{id:'snare',name:'Skarptromme',family:'drums'},{id:'hat',name:'Hi-hat',family:'drums'},{id:'bass',name:'Synthbass',family:'synth'},{id:'pad',name:'Pad',family:'synth'},{id:'lead',name:'Lead-synth',family:'synth'},{id:'keys',name:'Elektrisk piano',family:'keys'},{id:'perc',name:'Perkusjon',family:'drums'}];
 const templates={
  house:{bpm:124,kick:[0,4,8,12],snare:[4,12],hat:[2,6,10,14]},
  techno:{bpm:132,kick:[0,4,8,12],snare:[4,12],hat:[2,3,6,10,11,14]},
  'hip-hop':{bpm:90,kick:[0,6,8,11],snare:[4,12],hat:[0,2,4,6,8,10,12,14]},
  ambient:{bpm:72,kick:[],snare:[],hat:[]},
  'drum-and-bass':{bpm:174,kick:[0,10],snare:[4,12],hat:[0,2,4,6,8,10,12,14]}
 };
 const copy=x=>JSON.parse(JSON.stringify(x));
 const catalog=()=>({instruments:copy(instruments),templates:Object.keys(templates)});
 const validTempo=n=>Number.isInteger(n)&&n>=40&&n<=240;
 const validGain=n=>Number.isFinite(n)&&n>=-60&&n<=0;
 const validPan=n=>Number.isInteger(n)&&n>=-100&&n<=100;
 const validSteps=a=>Array.isArray(a)&&a.length===16&&a.every(v=>v===0||v===1);
 function validate(state){
  if(!state||!validTempo(state.bpm)||!Number.isInteger(state.swing)||state.swing<0||state.swing>50||!Array.isArray(state.tracks)||state.tracks.length>32)throw Error('invalid studio');
  const ids=new Set();
  for(const t of state.tracks){
   if(!t||typeof t.id!=='string'||!t.id||ids.has(t.id)||!instruments.some(i=>i.id===t.instrument)||!validGain(t.gainDb)||!validPan(t.pan)||typeof t.muted!=='boolean'||!validSteps(t.steps))throw Error('invalid track');
   ids.add(t.id);
  }
 }
 function createProject(genre='house'){
  if(!Object.hasOwn(templates,genre))throw Error('unknown genre');
  const p=templates[genre];
  return {bpm:p.bpm,swing:0,tracks:instruments.slice(0,3).map(i=>({id:i.id,instrument:i.id,gainDb:-12,pan:0,muted:false,steps:Array.from({length:16},(_,n)=>Number(p[i.id].includes(n)))}))};
 }
 function action(state,args){
  validate(state);const next=copy(state);let explanation;
  if(args?.type==='tempo'){
   if(!validTempo(args.bpm))throw Error('invalid tempo');
   next.bpm=args.bpm;explanation=`Tempo: ${state.bpm} → ${next.bpm} BPM.`;
  }else if(args?.type==='swing'){
   if(!Number.isInteger(args.swing)||args.swing<0||args.swing>50)throw Error('invalid swing');
   next.swing=args.swing;explanation=`Swing: ${state.swing} → ${next.swing} %.`;
  }else{
   const track=next.tracks.find(t=>t.id===args?.trackId);
   if(!track)throw Error('unknown track');
   if(args.type==='gain'){
    if(!validGain(args.gainDb))throw Error('invalid gain');
    explanation=`${track.id}: ${track.gainDb} → ${args.gainDb} dB.`;track.gainDb=args.gainDb;
   }else if(args.type==='pan'){
    if(!validPan(args.pan))throw Error('invalid pan');
    explanation=`${track.id}: panorering ${track.pan} → ${args.pan}.`;track.pan=args.pan;
   }else if(args.type==='mute'){
    if(typeof args.muted!=='boolean')throw Error('invalid mute');
    track.muted=args.muted;explanation=`${track.id}: ${track.muted?'dempet':'aktiv'}.`;
   }else if(args.type==='rhythm'){
    if(!validSteps(args.steps))throw Error('invalid rhythm');
    track.steps=[...args.steps];explanation=`${track.id}: ${track.steps.reduce((a,b)=>a+b,0)} slag på 16 trinn.`;
   }else throw Error('unknown studio action');
  }
  validate(next);return {state:next,explanation};
 }
 function propose({text,snapshot}){
  const clarify=()=>({status:'clarify',message:'Beskriv én konkret endring i tempo, swing, miks eller rytme.'});
  if(typeof text!=='string'||text.length>300||!Number.isSafeInteger(snapshot?.revision)||snapshot.revision<0)return clarify();
  const state=snapshot.state;try{validate(state);}catch{return clarify();}
  const s=text.normalize('NFC').toLocaleLowerCase('nb-NO').trim().replace(/\s+/gu,' ').replace(/[.!]$/u,'');
  const aliases={'basstrommen':'kick','skarptrommen':'snare','hi-haten':'hat','bassen':'bass','paden':'pad','lead-synthen':'lead','pianoet':'keys','perkusjonen':'perc'};
  let m,args;
  if((m=s.match(/^sett tempoet til (\d+) bpm$/u)))args={type:'tempo',bpm:Number(m[1])};
  else if((m=s.match(/^sett swing til (\d+) ?%$/u)))args={type:'swing',swing:Number(m[1])};
  else if((m=s.match(/^(?:demp|hev) ([\p{L}-]+) med (\d+(?:[,.]\d+)?) db$/u))){
   const instrument=Object.hasOwn(aliases,m[1])?aliases[m[1]]:null;const matches=state.tracks.filter(t=>t.instrument===instrument);
   if(matches.length!==1)return clarify();const t=matches[0];const sign=s.startsWith('demp')?-1:1;
   args={type:'gain',trackId:t.id,gainDb:Math.round((t.gainDb+sign*Number(m[2].replace(',','.')))*1000)/1000};
  }else if((m=s.match(/^sett ([\p{L}-]+) på trinn ([\d, ]+)$/u))){
   const instrument=Object.hasOwn(aliases,m[1])?aliases[m[1]]:null;const matches=state.tracks.filter(t=>t.instrument===instrument);
   if(matches.length!==1||! /^\d+(?:, ?\d+)*$/u.test(m[2]))return clarify();
   const steps=m[2].split(',').map(Number);
   if(steps.some(n=>!Number.isInteger(n)||n<1||n>16)||new Set(steps).size!==steps.length)return clarify();
   args={type:'rhythm',trackId:matches[0].id,steps:Array.from({length:16},(_,i)=>Number(steps.includes(i+1)))};
  }else return clarify();
  try{const preview=action(state,args);if(JSON.stringify(preview.state)===JSON.stringify(state))return {status:'no-change'};return {status:'proposal',action:'studio',args,expectedRevision:snapshot.revision,explanation:preview.explanation};}catch{return clarify();}
 }
 return {catalog,createProject,propose,actions:{'music:studio':action}};
}

// RC15: original synthesized presets, not recorded instrument samples.
export function createMusicStudioRC15(base){
 const copy=x=>JSON.parse(JSON.stringify(x));
 const drums={
 kick:{'dyp 808':{startHz:90,endHz:38,decay:.36},'stram 909':{startHz:185,endHz:48,decay:.12},'varm analog':{startHz:125,endHz:42,decay:.24}},
 snare:{'tørr skarp':{cutoff:1700,decay:.09},'bred clap':{cutoff:1100,decay:.23},'myk snare':{cutoff:650,decay:.18}},
 hat:{'lukket metall':{cutoff:8000,decay:.04},'åpen hi-hat':{cutoff:5500,decay:.32},'mørk hi-hat':{cutoff:3800,decay:.10}},
 perc:{'shaker':{cutoff:4500,decay:.12},'rim':{cutoff:2500,decay:.035},'støyklapp':{cutoff:1500,decay:.16}}
 };
 const synths={
 bass:{'subbass':{wave:'sine',cutoff:300,attack:5,decay:180,sustain:85,release:120},'acid bass':{wave:'sawtooth',cutoff:1000,resonance:8,attack:2,decay:140,sustain:30,release:70},'rund bass':{wave:'triangle',cutoff:800,attack:12,decay:180,sustain:75,release:160}},
 pad:{'luftig pad':{wave:'sine',cutoff:4200,attack:500,decay:300,sustain:85,release:1200,lfoRate:.4,lfoDepth:150},'varm flate':{wave:'triangle',cutoff:1100,attack:250,decay:400,sustain:80,release:800},'mørk drone':{wave:'sawtooth',cutoff:350,attack:800,decay:500,sustain:90,release:1500}},
 lead:{'syrelead':{wave:'sawtooth',cutoff:2500,resonance:7,attack:3,decay:100,sustain:60,release:100},'chiptune':{wave:'square',cutoff:9000,attack:0,decay:80,sustain:80,release:50},'fløytelead':{wave:'sine',cutoff:3500,attack:45,decay:120,sustain:90,release:180,lfoRate:5,lfoDepth:100}},
 keys:{'myke tangenter':{wave:'triangle',cutoff:1800,attack:8,decay:450,sustain:25,release:250},'klokke':{wave:'sine',cutoff:6000,attack:0,decay:600,sustain:5,release:350},'plukk':{wave:'triangle',cutoff:4500,attack:0,decay:120,sustain:0,release:80}}
 };
 const aliases={basstrommen:'kick',skarptrommen:'snare','hi-haten':'hat',perkusjonen:'perc',bassen:'bass',paden:'pad','lead-synthen':'lead',pianoet:'keys'};
 function validate(state){
  base.actions['music:studio'](state,{type:'tempo',bpm:state.bpm});
  for(const t of state.tracks)if(t.drumPreset!==undefined&&(!Object.hasOwn(drums,t.instrument)||!Object.hasOwn(drums[t.instrument],t.drumPreset)))throw Error('invalid drum preset');
 }
 function library(){return [...Object.entries(drums),...Object.entries(synths)].map(([instrument,presets])=>({instrument,kind:Object.hasOwn(drums,instrument)?'drum':'synth',presets:Object.keys(presets)}));}
 function drumPatch(t){return copy(drums[t.instrument]?.[t.drumPreset]??{});}
 function action(state,args){
  validate(state);
  if(args?.type==='add-percussion'){
   if(state.tracks.some(t=>t.instrument==='perc'||t.id==='perc')||state.tracks.length>=32)throw Error('percussion already exists');
   const next=copy(state);next.tracks.push({id:'perc',instrument:'perc',gainDb:-20,pan:15,muted:false,steps:Array.from({length:16},(_,i)=>Number(i===6||i===14)),drumPreset:'shaker'});
   validate(next);return {state:next,explanation:'La til perkusjon med shaker på trinn 7 og 15.'};
  }
  if(args?.type!=='library-preset')return base.actions['music:studio'](state,args);
  const t=state.tracks.find(t=>t.id===args.trackId);
  if(!t||typeof args.preset!=='string')throw Error('invalid preset');
  if(Object.hasOwn(drums,t.instrument)&&Object.hasOwn(drums[t.instrument],args.preset)){
   const next=copy(state);next.tracks.find(x=>x.id===t.id).drumPreset=args.preset;
   validate(next);return {state:next,explanation:t.id+': '+args.preset+' (syntetisk trommelyd).'};
  }
  if(!Object.hasOwn(synths,t.instrument)||!Object.hasOwn(synths[t.instrument],args.preset))throw Error('unknown instrument preset');
  const defaults=base.synth({...t,synth:undefined});
  const r=base.actions['music:studio'](state,{type:'synth',trackId:t.id,patch:{...defaults,...synths[t.instrument][args.preset]}});
  return {...r,explanation:t.id+': '+args.preset+'\n'+r.explanation};
 }
 function propose({text,snapshot}){
  if(typeof text!=='string'||text.length>500||!Number.isSafeInteger(snapshot?.revision)||snapshot.revision<0)return {status:'clarify'};
  const s=text.normalize('NFC').toLowerCase().trim().replace(/\s+/g,' ').replace(/[.!]$/,'');
  const m=s.match(/^bruk preset (.+) på ([\p{L}-]+)$/u);
  if(!m&&s!=='legg til perkusjon')return base.propose({text,snapshot});
  try{
   let args={type:'add-percussion'};
   if(m){const matches=snapshot.state.tracks.filter(t=>t.instrument===aliases[m[2]]);if(matches.length!==1)throw Error('unknown track');args={type:'library-preset',trackId:matches[0].id,preset:m[1]};}
   const r=action(snapshot.state,args);return JSON.stringify(r.state)===JSON.stringify(snapshot.state)?{status:'no-change'}:{status:'proposal',action:'studio',args,expectedRevision:snapshot.revision,explanation:r.explanation};
  }catch(e){return {status:'clarify',message:e.message};}
 }
 function serialize(state){
  validate(state);const p=JSON.parse(base.serialize(state));p.version=5;
  for(const t of p.state.tracks){const src=state.tracks.find(x=>x.id===t.id);if(src.drumPreset!==undefined)t.drumPreset=src.drumPreset;}
  return JSON.stringify(p);
 }
 function deserialize(raw){
  if(typeof raw!=='string'||raw.length>1000000)throw Error('invalid project file');
  const p=JSON.parse(raw);if(p?.schema!=='aha-music-project'||![1,2,3,4,5].includes(p.version))throw Error('unsupported project file');
  if(p.version!==5)return base.deserialize(raw);
  validate(p.state);const state=base.deserialize(JSON.stringify({...p,version:4}));
  for(const t of state.tracks){const src=p.state.tracks.find(x=>x.id===t.id);if(src.drumPreset!==undefined)t.drumPreset=src.drumPreset;}
  validate(state);return state;
 }
 return {...base,propose,actions:{'music:studio':action},library,drumPatch,serialize,deserialize};
}

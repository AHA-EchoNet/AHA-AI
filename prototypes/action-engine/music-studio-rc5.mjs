// RC5 instrument workshop.
export function createMusicStudioRC5(base){
 const copy=x=>JSON.parse(JSON.stringify(x));
 const pitched=['bass','pad','lead','keys'];
 const defaults={bass:{wave:'triangle',cutoff:1200,resonance:1,attack:10,decay:110,sustain:70,release:90,lfoRate:2,lfoDepth:0},pad:{wave:'sine',cutoff:2200,resonance:1,attack:180,decay:250,sustain:80,release:450,lfoRate:.5,lfoDepth:0},lead:{wave:'sawtooth',cutoff:3500,resonance:1,attack:12,decay:140,sustain:75,release:100,lfoRate:4,lfoDepth:0},keys:{wave:'triangle',cutoff:2800,resonance:1,attack:5,decay:200,sustain:45,release:120,lfoRate:2,lfoDepth:0}};
 const ranges={cutoff:[80,12000],resonance:[.1,12],attack:[0,2000],decay:[0,2000],sustain:[0,100],release:[5,2000],lfoRate:[.1,12],lfoDepth:[0,1000]};
 const waves={sinus:'sine',triangel:'triangle',sagtann:'sawtooth',firkant:'square'};
 const presets={mork:{wave:'triangle',cutoff:450,resonance:.8,attack:15,decay:180,sustain:75,release:180,lfoRate:1.5,lfoDepth:60},myk:{wave:'sine',cutoff:1800,resonance:.5,attack:160,decay:300,sustain:80,release:500,lfoRate:.5,lfoDepth:100},skarp:{wave:'sawtooth',cutoff:6000,resonance:2,attack:5,decay:100,sustain:65,release:80,lfoRate:4,lfoDepth:0},pulserende:{wave:'square',cutoff:1700,resonance:2,attack:5,decay:120,sustain:65,release:100,lfoRate:3,lfoDepth:350}};
 const names={bassen:'bass',paden:'pad','lead-synthen':'lead',pianoet:'keys'};
 const fields={filter:['cutoff','hz'],resonans:['resonance',''],attack:['attack','ms'],decay:['decay','ms'],sustain:['sustain','%'],release:['release','ms'],'lfo-hastighet':['lfoRate','hz'],'lfo-dybde':['lfoDepth','hz']};
 const synth=t=>({...defaults[t.instrument],...t.synth});
 function validatePatch(p){
  if(!p||typeof p!=='object'||Array.isArray(p))throw Error('invalid synth');
  for(const [key,val] of Object.entries(p)){
   if(key==='wave'){if(!Object.values(waves).includes(val))throw Error('invalid waveform');}
   else if(!Object.hasOwn(ranges,key)||!Number.isFinite(val)||val<ranges[key][0]||val>ranges[key][1])throw Error('invalid synth parameter');
  }
 }
 function validate(state){
  base.actions['music:studio'](state,{type:'tempo',bpm:state.bpm});
  for(const t of state.tracks)if(t.synth!==undefined){if(!pitched.includes(t.instrument))throw Error('not melodic');validatePatch(t.synth);}
 }
 function action(state,args){
  validate(state);
  if(args?.type!=='synth')return base.actions['music:studio'](state,args);
  const next=copy(state),t=next.tracks.find(t=>t.id===args.trackId);
  if(!t||!pitched.includes(t.instrument))throw Error('invalid synth track');
  validatePatch(args.patch);
  if(Object.keys(args.patch).length<1)throw Error('empty synth patch');
  const old=synth(t),updated={...old,...args.patch};validatePatch(updated);
  const changed=Object.keys(updated).filter(k=>old[k]!==updated[k]);
  if(changed.length)t.synth=updated;
  return {state:next,explanation:changed.map(k=>`${t.id} · ${k}: ${old[k]} → ${updated[k]}`).join('\n')||'Ingen endring nødvendig.'};
 }
 function propose({text,snapshot}){
  const clarify=()=>({status:'clarify',message:'Velg ett melodispor og en instrumentinnstilling, for eksempel Sett filter på bassen til 600 Hz.'});
  if(typeof text!=='string'||text.length>500||!Number.isSafeInteger(snapshot?.revision)||snapshot.revision<0)return clarify();
  const state=snapshot.state;try{validate(state)}catch{return clarify()}
  const s=text.normalize('NFC').toLowerCase().trim().replace(/\s+/g,' ').replace(/[.!]$/,'');
  let m,alias,patch;
  if(s==='jeg vil ha en mørkere og dypere bass, med litt bevegelse i lyden og en mykere avslutning'){
   alias='bassen';patch=presets.mork;
  }else if((m=s.match(/^bruk (mørk|myk|skarp|pulserende) lyd på (bassen|paden|lead-synthen|pianoet)$/))){
   alias=m[2];patch=presets[m[1]==='mørk'?'mork':m[1]];
  }else if((m=s.match(/^sett bølgeform på (bassen|paden|lead-synthen|pianoet) til (sinus|triangel|sagtann|firkant)$/))){
   alias=m[1];patch={wave:waves[m[2]]};
  }else if((m=s.match(/^sett (filter|resonans|attack|decay|sustain|release|lfo-hastighet|lfo-dybde) på (bassen|paden|lead-synthen|pianoet) til (\d+(?:[,.]\d+)?) ?(hz|ms|%)?$/))){
   const [key,unit]=fields[m[1]];if((m[4]??'')!==unit)return clarify();alias=m[2];patch={[key]:Number(m[3].replace(',','.'))};
  }else return base.propose({text,snapshot});
  const matches=state.tracks.filter(t=>t.instrument===names[alias]);if(matches.length!==1)return clarify();
  const args={type:'synth',trackId:matches[0].id,patch:copy(patch)};
  try{const r=action(state,args);return JSON.stringify(r.state)===JSON.stringify(state)?{status:'no-change'}:{status:'proposal',action:'studio',args,expectedRevision:snapshot.revision,explanation:r.explanation};}catch{return clarify()}
 }
 function serialize(state){
  validate(state);const p=JSON.parse(base.serialize(state));p.version=2;
  for(const t of p.state.tracks){const original=state.tracks.find(x=>x.id===t.id);if(original.synth!==undefined)t.synth=copy(original.synth);}
  return JSON.stringify(p);
 }
 function deserialize(raw){
  if(typeof raw!=='string'||raw.length>1000000)throw Error('invalid project file');
  const p=JSON.parse(raw);if(p?.schema!=='aha-music-project'||![1,2].includes(p.version))throw Error('unsupported project file');
  if(p.version===1)return base.deserialize(raw);
  validate(p.state);const state=base.deserialize(JSON.stringify({...p,version:1}));
  for(const t of state.tracks){const original=p.state.tracks.find(x=>x.id===t.id);if(original.synth!==undefined)t.synth=copy(original.synth);}
  validate(state);return state;
 }
 return {...base,propose,actions:{'music:studio':action},synth,serialize,deserialize};
}

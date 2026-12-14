// RC23: rhythmic sidechain emulation, not a signal-driven compressor.
export function createMusicStudioRC23(base,{maxBars=16}={}){
 const clone=x=>JSON.parse(JSON.stringify(x)),aliases={basstrommen:'kick',skarptrommen:'snare','hi-haten':'hat',perkusjonen:'perc',bassen:'bass',paden:'pad','lead-synthen':'lead',pianoet:'keys'};
 const finite=(v,min,max)=>Number.isFinite(v)&&v>=min&&v<=max;
 function validate(s){
  base.actions['music:studio'](s,{type:'tempo',bpm:s.bpm});
  for(const t of s.tracks){
   const p=t.production;if(p===undefined)continue;
   if(!p||typeof p!=='object'||Array.isArray(p)||Object.keys(p).some(k=>!['duck','filter'].includes(k)))throw Error('invalid production settings');
   if(p.duck!==undefined&&(t.instrument==='kick'||!p.duck||Object.keys(p.duck).some(k=>!['depthDb','releaseMs'].includes(k))||!finite(p.duck.depthDb,0,24)||!finite(p.duck.releaseMs,20,500)))throw Error('invalid sidechain');
   if(p.filter!==undefined){if(!Array.isArray(p.filter)||p.filter.length>maxBars)throw Error('invalid filter lane');let last=0;for(const point of p.filter){if(!point||!Number.isInteger(point.bar)||point.bar<=last||point.bar>(s.bars??1)||!finite(point.hz,80,16000))throw Error('invalid filter point');last=point.bar;}}
  }
 }
 function filterAt(track,step){
  const pos=step/16+1;let previous={bar:1,hz:16000};
  for(const p of track.production?.filter??[]){if(pos<p.bar)return previous.hz*(p.hz/previous.hz)**((pos-previous.bar)/(p.bar-previous.bar));previous=p;}
  return previous.hz;
 }
 function schedule(state,track,step,time,duration,bus){
  if(!bus||!track.production)return;
  if(track.production.filter?.length)bus.sweepFilter({from:filterAt(track,step),to:filterAt(track,step+1),time,duration});
  const duck=track.production.duck;
  if(duck?.depthDb>0){
   const triggered=base.audibleTracks(state).some(t=>t.instrument==='kick'&&base.stepsFor(t,Math.floor(step/16)+1)[step%16]===1);
   if(triggered)bus.duck({depthDb:duck.depthDb,releaseMs:duck.releaseMs,time,duration});
  }
 }
 function action(state,args){
  validate(state);
  if(args?.type==='bars'&&state.tracks.some(t=>t.production?.filter?.some(p=>p.bar>args.bars)))throw Error('Filterpunkter ligger utenfor det kortere arrangementet.');
  if(!['ducking','filter-point'].includes(args?.type)){
   const r=base.actions['music:studio'](state,args);
   // RC22 shapes via its own older project serializer; preserve independent lanes.
   if(args?.type==='shape-arrangement')for(const t of r.state.tracks){const prev=state.tracks.find(x=>x.id===t.id);if(prev?.production!==undefined)t.production=clone(prev.production);}
   validate(r.state);return r;
  }
  const next=clone(state),track=next.tracks.find(t=>t.id===args.trackId);if(!track)throw Error('Ukjent spor.');
  track.production??={};
  let explanation;
  if(args.type==='ducking'){
   if(track.instrument==='kick')throw Error('Basstrommen kan ikke dempe seg selv.');
   if(args.depthDb===0){delete track.production.duck;explanation=`${track.id}: rytmisk sidechain-demping av.`;}
   else{track.production.duck={depthDb:args.depthDb,releaseMs:args.releaseMs};explanation=`${track.id}: ${args.depthDb} dB rytmisk demping ved basstrommeslag, release ${args.releaseMs} ms (avkortes før neste trinn).`;}
  }else{
   if(!Number.isInteger(args.bar)||args.bar<1||args.bar>(next.bars??1)||!(args.hz===null||finite(args.hz,80,16000)))throw Error('Ugyldig filterpunkt.');
   const points=(track.production.filter??[]).filter(p=>p.bar!==args.bar);
   if(args.hz!==null)points.push({bar:args.bar,hz:args.hz});
   points.sort((a,b)=>a.bar-b.bar);if(points.length)track.production.filter=points;else delete track.production.filter;
   explanation=`${track.id}: lavpassfilter i takt ${args.bar}: ${args.hz===null?'fjernet':args.hz+' Hz'}.`;
  }
  if(!Object.keys(track.production).length)delete track.production;
  validate(next);return {state:next,explanation};
 }
 function propose({text,snapshot}){
  if(typeof text!=='string'||text.length>500||!Number.isSafeInteger(snapshot?.revision)||snapshot.revision<0)return {status:'clarify'};
  const normalized=text.normalize('NFC').toLowerCase().trim().replace(/\s+/g,' ').replace(/[.!]$/,'');
  const d=normalized.match(/^sett sidechain på ([\p{L}-]+) til (\d+(?:[,.]\d+)?) db med (\d+) ms release$/u),off=normalized.match(/^slå av sidechain på ([\p{L}-]+)$/u),f=normalized.match(/^automatiser filter på ([\p{L}-]+) i takt (\d+) til (\d+) hz$/u),remove=normalized.match(/^fjern automatisering av filter på ([\p{L}-]+) i takt (\d+)$/u);
  const match=d??off??f??remove;if(!match){const proposal=base.propose({text,snapshot});if(proposal.status==='proposal'){try{action(snapshot.state,proposal.args);}catch(e){return {status:'clarify',message:e.message};}}return proposal;}
  try{const matches=snapshot.state.tracks.filter(t=>t.instrument===aliases[match[1]]);if(matches.length!==1)throw Error('Velg et entydig spor.');
   const args=d||off?{type:'ducking',trackId:matches[0].id,depthDb:off?0:Number(d[2].replace(',','.')),releaseMs:off?100:Number(d[3])}:{type:'filter-point',trackId:matches[0].id,bar:Number(match[2]),hz:remove?null:Number(f[3])};
   const r=action(snapshot.state,args);return JSON.stringify(r.state)===JSON.stringify(snapshot.state)?{status:'no-change'}:{status:'proposal',action:'studio',args,expectedRevision:snapshot.revision,explanation:r.explanation};
  }catch(e){return {status:'clarify',message:e.message};}
 }
 function serialize(state){
  validate(state);const p=JSON.parse(base.serialize(state));p.version=7;
  for(const t of p.state.tracks){const prev=state.tracks.find(x=>x.id===t.id);if(prev.production!==undefined)t.production=clone(prev.production);}
  return JSON.stringify(p);
 }
 function deserialize(raw){
  if(typeof raw!=='string'||raw.length>1000000)throw Error('invalid project file');
  const p=JSON.parse(raw);if(p?.schema!=='aha-music-project'||![1,2,3,4,5,6,7].includes(p.version))throw Error('unsupported project file');
  if(p.version!==7)return base.deserialize(raw);
  validate(p.state);const state=base.deserialize(JSON.stringify({...p,version:6}));
  for(const t of state.tracks){const prev=p.state.tracks.find(x=>x.id===t.id);if(prev.production!==undefined)t.production=clone(prev.production);}
  validate(state);return state;
 }
 return {...base,actions:{'music:studio':action},propose,serialize,deserialize,filterAt,scheduleProduction:schedule};
}

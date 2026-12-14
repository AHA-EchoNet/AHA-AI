export function createDrumVoice(audio,track,time,destination,random=Math.random){
 if(track.muted||track.gainDb<=-60||!['kick','snare','hat','perc'].includes(track.instrument))return null;
 const patch=track.drumPatch??{};
 const gain=audio.createGain(),volume=Math.pow(10,track.gainDb/20)*.35;
 gain.connect(destination);
 if(track.instrument==='kick'){
  const duration=patch.decay??.18,osc=audio.createOscillator();osc.frequency.setValueAtTime(patch.startHz??145,time);osc.frequency.exponentialRampToValueAtTime(patch.endHz??43,time+duration*.61);
  gain.gain.setValueAtTime(Math.max(.0001,volume),time);gain.gain.exponentialRampToValueAtTime(.0001,time+duration);
  osc.connect(gain);
  return {source:osc,nodes:[osc,gain],start(){osc.start(time);osc.stop(time+duration+.01);}};
 }
 const duration=patch.decay??(track.instrument==='hat'?.055:track.instrument==='perc'?.12:.15),buffer=audio.createBuffer(1,Math.max(1,Math.floor(audio.sampleRate*duration)),audio.sampleRate),samples=buffer.getChannelData(0);
 for(let i=0;i<samples.length;i++)samples[i]=(random()*2-1)*(1-i/samples.length);
 const src=audio.createBufferSource(),filter=audio.createBiquadFilter();src.buffer=buffer;filter.type='highpass';filter.frequency.value=patch.cutoff??(track.instrument==='hat'?6500:track.instrument==='perc'?4500:1000);src.connect(filter);filter.connect(gain);gain.gain.setValueAtTime(volume,time);
 return {source:src,nodes:[src,filter,gain],start(){src.start(time);}};
}

export function createRenderPlan(studio,state,{sampleRate=44100,tailSeconds=4,longExport=false}={}){
 studio.actions['music:studio'](state,{type:'tempo',bpm:state.bpm});
 if(![44100,48000].includes(sampleRate)||!Number.isFinite(tailSeconds)||tailSeconds<0||tailSeconds>5)throw Error('invalid render options');
 const bars=state.bars??1,base=60/state.bpm/4;
 const at=step=>base*(step+(step%2?state.swing/100:0));
 const events=[],length=bars*16,tracks=typeof studio.audibleTracks==='function'?studio.audibleTracks(state):state.tracks.filter(t=>!t.muted&&t.gainDb>-60);
 for(const track of tracks){
  if(['kick','snare','hat','perc'].includes(track.instrument)){
   for(let i=0;i<length;i++)if(studio.stepsFor(track,Math.floor(i/16)+1)[i%16])events.push({type:'drum',trackId:track.id,time:at(i)});
  }
  if(['bass','pad','lead','keys'].includes(track.instrument))for(const n of track.notes??[])events.push({type:'note',trackId:track.id,time:at(n.step),duration:at(n.step+n.length)-at(n.step),note:{...n}});
 }
 events.sort((a,b)=>a.time-b.time||a.trackId.localeCompare(b.trackId));
 if(events.length>12000)throw Error('render event limit');
 const duration=at(length)+tailSeconds,frames=Math.ceil(duration*sampleRate);
 if(frames>(longExport===true?19000000:6000000))throw Error('render size limit');
 return {sampleRate,frames,duration,arrangementSeconds:at(length),events,tracks:tracks.map(t=>JSON.parse(JSON.stringify(t)))};
}

export function encodePcmWav(buffer,{longExport=false}={}){
 const channels=buffer.numberOfChannels,rate=buffer.sampleRate,frames=buffer.length;
 if(![1,2].includes(channels)||!Number.isInteger(rate)||rate<8000||rate>192000||!Number.isInteger(frames)||frames<1||frames>(longExport===true?19000000:6000000))throw Error('invalid audio buffer');
 const bytes=new Uint8Array(44+frames*channels*2),v=new DataView(bytes.buffer);
 const str=(offset,s)=>{for(let i=0;i<s.length;i++)bytes[offset+i]=s.charCodeAt(i);};
 str(0,'RIFF');v.setUint32(4,bytes.length-8,true);str(8,'WAVE');str(12,'fmt ');v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,channels,true);v.setUint32(24,rate,true);v.setUint32(28,rate*channels*2,true);v.setUint16(32,channels*2,true);v.setUint16(34,16,true);str(36,'data');v.setUint32(40,frames*channels*2,true);
 const data=Array.from({length:channels},(_,i)=>buffer.getChannelData(i));let clipped=0,peak=0;
 for(let f=0;f<frames;f++)for(let c=0;c<channels;c++){
  const raw=data[c][f];if(!Number.isFinite(raw))throw Error('non-finite audio');peak=Math.max(peak,Math.abs(raw));if(Math.abs(raw)>1)clipped++;
  const s=Math.max(-1,Math.min(1,raw));v.setInt16(44+(f*channels+c)*2,Math.round(s<0?s*32768:s*32767),true);
 }
 return {bytes,clippedSamples:clipped,peak};
}

export async function renderMusicWav({studio,state,OfflineContext,createTrackBus,createSynthVoice,createDrumVoice,sampleRate=44100,analyzeBuffer,includeAudio=false,trackId,createTransitionVoice,longExport=false,fxOnly=false}){
 if(typeof OfflineContext!=='function')throw Error('OfflineAudioContext unavailable');
 if(fxOnly&&trackId!==undefined)throw Error('choose one export source');
 if(longExport===true&&typeof analyzeBuffer==='function')throw Error('long export does not support signal analysis');
 const plan=createRenderPlan(studio,state,{sampleRate,longExport});
 if(trackId!==undefined){
  if(typeof trackId!=='string'||!plan.tracks.some(t=>t.id===trackId))throw Error('track is not audible in current mix');
  plan.tracks=plan.tracks.filter(t=>t.id===trackId);plan.events=plan.events.filter(e=>e.trackId===trackId);
 }
 if(fxOnly){plan.tracks=[];plan.events=[];}
 const audio=new OfflineContext(2,plan.frames,plan.sampleRate);
 const master=audio.createGain();master.gain.value=.45*10**((state.masterDb??0)/20);master.connect(audio.destination);
 const buses=new Map(),tracks=new Map(plan.tracks.map(t=>[t.id,t]));
 // Stable per-track noise: isolated renders use the same random sequence as the full mix.
 const randoms=new Map();
 for(const t of plan.tracks){let seed=19421;for(let i=0;i<t.id.length;i++)seed=Math.imul(seed^t.id.charCodeAt(i),16777619)>>>0;randoms.set(t.id,()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;});}
 try{
  for(const t of plan.tracks)buses.set(t.id,createTrackBus(audio,t,studio.effects(t),master));
  if(typeof studio.valueAt==='function'){
   const base=60/state.bpm/4,at=i=>base*(i+(i%2?state.swing/100:0));
   for(const t of plan.tracks)if(Object.values(t.automation??{}).some(points=>points.length)){
    for(let i=0;i<(state.bars??1)*16;i++)buses.get(t.id).automate({gainStart:studio.valueAt(t,'gain',i),gainEnd:studio.valueAt(t,'gain',i+1),panStart:studio.valueAt(t,'pan',i),panEnd:studio.valueAt(t,'pan',i+1),time:at(i),duration:at(i+1)-at(i)});
   }
  }
  if(typeof studio.scheduleProduction==='function'){
   const stepSeconds=60/state.bpm/4,at=i=>stepSeconds*(i+(i%2?state.swing/100:0));
   for(const t of plan.tracks)if(t.production)for(let i=0;i<(state.bars??1)*16;i++)studio.scheduleProduction(state,t,i,at(i),at(i+1)-at(i),buses.get(t.id));
  }
  for(const e of plan.events){
   const t=tracks.get(e.trackId),destination=buses.get(t.id).input;
   const voice=e.type==='drum'?createDrumVoice(audio,typeof studio.drumPatch==='function'?{...t,drumPatch:studio.drumPatch(t)}:t,e.time,destination,randoms.get(t.id)):createSynthVoice(audio,studio.synth(t),e.note,{time:e.time,duration:e.duration,volume:Math.pow(10,t.gainDb/20)*e.note.velocity*.12,destination});
   if(voice)voice.start();
  }
  let transitionCount=0;
  if(trackId===undefined&&typeof studio.transitionsAt==='function'&&typeof createTransitionVoice==='function'){
   const stepSeconds=60/state.bpm/4;
   for(let i=0;i<(state.bars??1)*16;i+=16)for(const e of studio.transitionsAt(state,i)){
    createTransitionVoice(audio,e,i*stepSeconds,master).start();transitionCount++;
   }
  }
  const buffer=await audio.startRendering();
  if(typeof analyzeBuffer==='function')return {analysis:analyzeBuffer(buffer,{arrangementSeconds:plan.arrangementSeconds,bars:state.bars??1}),...(includeAudio?encodePcmWav(buffer):{}),duration:plan.duration,events:plan.events.length+transitionCount};
  return {...encodePcmWav(buffer,{longExport}),duration:plan.duration,events:plan.events.length+transitionCount};
 }finally{for(const b of buses.values())b.dispose();master.disconnect();}
}

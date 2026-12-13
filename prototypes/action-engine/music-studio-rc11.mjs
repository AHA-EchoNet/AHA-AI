// RC11: gain attenuation and absolute stereo pan automation.
export function createMusicStudioRC11(base,{maxBars=16}={}){
 const clone=x=>JSON.parse(JSON.stringify(x));
 const fields={gain:[-60,0],pan:[-100,100]};
 const aliases={basstrommen:'kick',skarptrommen:'snare','hi-haten':'hat',perkusjonen:'perc',bassen:'bass',paden:'pad','lead-synthen':'lead',pianoet:'keys'};
 function validate(s){
  base.actions['music:studio'](s,{type:'tempo',bpm:s.bpm});
  for(const t of s.tracks){
   if(t.automation===undefined)continue;
   if(!t.automation||typeof t.automation!=='object'||Array.isArray(t.automation))throw Error('invalid automation');
   for(const [field,points] of Object.entries(t.automation)){
    if(!Object.hasOwn(fields,field)||!Array.isArray(points)||points.length>maxBars)throw Error('invalid automation lane');
    let last=0;for(const p of points){if(!p||!Number.isInteger(p.bar)||p.bar<=last||p.bar>(s.bars??1)||!Number.isFinite(p.value)||p.value<fields[field][0]||p.value>fields[field][1])throw Error('invalid automation point');last=p.bar;}
   }
  }
 }
 function valueAt(track,field,step){
  const points=track.automation?.[field]??[],initial=field==='gain'?0:track.pan;
  const position=step/16+1;let previous={bar:1,value:initial};
  for(const p of points){
   if(position<p.bar)return previous.value+(p.value-previous.value)*(position-previous.bar)/(p.bar-previous.bar);
   previous=p;
  }return previous.value;
 }
 function action(state,args){
  validate(state);
  if(args?.type==='bars'&&state.tracks.some(t=>Object.values(t.automation??{}).some(points=>points.some(p=>p.bar>args.bars))))throw Error('automation outside shortened arrangement');
  if(args?.type!=='automation')return base.actions['music:studio'](state,args);
  const next=clone(state),t=next.tracks.find(t=>t.id===args.trackId);
  if(!t||!Object.hasOwn(fields,args.field)||!Number.isInteger(args.bar)||args.bar<1||args.bar>(next.bars??1)||!(args.value===null||Number.isFinite(args.value)&&args.value>=fields[args.field][0]&&args.value<=fields[args.field][1]))throw Error('invalid automation point');
  const points=(t.automation?.[args.field]??[]).filter(p=>p.bar!==args.bar);
  if(args.value!==null)points.push({bar:args.bar,value:args.value});
  points.sort((a,b)=>a.bar-b.bar);t.automation={...t.automation,[args.field]:points};
  validate(next);return {state:next,explanation:`${t.id}: ${args.field==='gain'?'volumautomatisering (relativ dB)':'panorering (%)'} i takt ${args.bar}: ${args.value===null?'fjernet':args.value}. Lineær overgang mellom punktene.`};
 }
 function propose({text,snapshot}){
  if(typeof text!=='string'||text.length>500||!Number.isSafeInteger(snapshot?.revision)||snapshot.revision<0)return {status:'clarify'};
  const s=text.normalize('NFC').toLowerCase().trim().replace(/\s+/g,' ').replace(/[.!]$/,'');
  const m=s.match(/^automatiser (volum|panorering) på (basstrommen|skarptrommen|hi-haten|perkusjonen|bassen|paden|lead-synthen|pianoet) i takt (\d+) til (-?\d+(?:[,.]\d+)?) ?(db|%)$/);
  const remove=s.match(/^fjern automatisering av (volum|panorering) på (basstrommen|skarptrommen|hi-haten|perkusjonen|bassen|paden|lead-synthen|pianoet) i takt (\d+)$/);
  if(!m&&!remove)return base.propose({text,snapshot});
  const r=m??remove,field=r[1]==='volum'?'gain':'pan';
  if(m&&m[5]!== (field==='gain'?'db':'%'))return {status:'clarify'};
  try{
   const tracks=snapshot.state.tracks.filter(t=>t.instrument===aliases[r[2]]);
   if(tracks.length!==1)throw Error('ambiguous track');
   const args={type:'automation',trackId:tracks[0].id,field,bar:Number(r[3]),value:remove?null:Number(m[4].replace(',','.'))};
   const result=action(snapshot.state,args);return {status:'proposal',action:'studio',args,expectedRevision:snapshot.revision,explanation:result.explanation};
  }catch(e){return {status:'clarify',message:e.message};}
 }
 function serialize(state){
  validate(state);const p=JSON.parse(base.serialize(state));p.version=3;
  for(const t of p.state.tracks){const source=state.tracks.find(x=>x.id===t.id);if(source.automation!==undefined)t.automation=clone(source.automation);}
  return JSON.stringify(p);
 }
 function deserialize(raw){
  if(typeof raw!=='string'||raw.length>1000000)throw Error('invalid project file');
  const p=JSON.parse(raw);if(p?.schema!=='aha-music-project'||![1,2,3].includes(p.version))throw Error('unsupported project file');
  if(p.version!==3)return base.deserialize(raw);
  validate(p.state);const state=base.deserialize(JSON.stringify({...p,version:2}));
  for(const t of state.tracks){const source=p.state.tracks.find(x=>x.id===t.id);if(source.automation!==undefined)t.automation=clone(source.automation);}
  validate(state);return state;
 }
 return {...base,propose,actions:{'music:studio':action},serialize,deserialize,valueAt};
}

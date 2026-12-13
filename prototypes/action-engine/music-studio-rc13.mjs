// RC13: channel state and shared audibility.
export function createMusicStudioRC13(base){
 const aliases={basstrommen:'kick',skarptrommen:'snare','hi-haten':'hat',bassen:'bass',paden:'pad','lead-synthen':'lead',pianoet:'keys',perkusjonen:'perc'};
 const copy=x=>JSON.parse(JSON.stringify(x));
 function validate(state){
  base.actions['music:studio'](state,{type:'tempo',bpm:state.bpm});
  for(const t of state.tracks)if(t.solo!==undefined&&typeof t.solo!=='boolean')throw Error('invalid solo');
 }
 function audibleTracks(state){
  const solo=state.tracks.some(t=>t.solo===true);
  return state.tracks.filter(t=>!t.muted&&t.gainDb>-60&&(!solo||t.solo===true));
 }
 function action(state,args){
  validate(state);
  if(args?.type!=='solo')return base.actions['music:studio'](state,args);
  const next=copy(state),track=next.tracks.find(t=>t.id===args.trackId);
  if(!track||typeof args.solo!=='boolean')throw Error('invalid solo');
  track.solo=args.solo;
  return {state:next,explanation:`${track.id}: solo ${track.solo?'på':'av'}. Mute har forrang.`};
 }
 function propose({text,snapshot}){
  if(typeof text!=='string'||text.length>500||!Number.isSafeInteger(snapshot?.revision)||snapshot.revision<0)return {status:'clarify'};
  const s=text.normalize('NFC').toLowerCase().trim().replace(/\s+/g,' ').replace(/[.!]$/,'');
  const volume=s.match(/^sett volum på ([\p{L}-]+) til (-?\d+(?:[,.]\d+)?) db$/u);
  const toggle=s.match(/^sett (mute|solo) på ([\p{L}-]+) (på|av)$/u);
  if(!volume&&!toggle)return base.propose({text,snapshot});
  try{
   const instrument=aliases[volume?volume[1]:toggle[2]],tracks=snapshot.state.tracks.filter(t=>t.instrument===instrument);
   if(tracks.length!==1)throw Error('ambiguous track');
   const trackId=tracks[0].id;
   const args=volume?{type:'gain',trackId,gainDb:Number(volume[2].replace(',','.'))}:toggle[1]==='mute'?{type:'mute',trackId,muted:toggle[3]==='på'}:{type:'solo',trackId,solo:toggle[3]==='på'};
   const r=action(snapshot.state,args);
   return JSON.stringify(r.state)===JSON.stringify(snapshot.state)?{status:'no-change'}:{status:'proposal',action:'studio',args,expectedRevision:snapshot.revision,explanation:r.explanation};
  }catch(e){return {status:'clarify',message:e.message};}
 }
 function serialize(state){
  validate(state);const p=JSON.parse(base.serialize(state));p.version=4;
  for(const t of p.state.tracks){const src=state.tracks.find(x=>x.id===t.id);if(src.solo!==undefined)t.solo=src.solo;}
  return JSON.stringify(p);
 }
 function deserialize(raw){
  if(typeof raw!=='string'||raw.length>1000000)throw Error('invalid project file');
  const p=JSON.parse(raw);
  if(p?.schema!=='aha-music-project'||![1,2,3,4].includes(p.version))throw Error('unsupported project file');
  if(p.version!==4)return base.deserialize(raw);
  validate(p.state);const state=base.deserialize(JSON.stringify({...p,version:3}));
  for(const t of state.tracks){const source=p.state.tracks.find(x=>x.id===t.id);if(source.solo!==undefined)t.solo=source.solo;}
  validate(state);return state;
 }
 return {...base,propose,actions:{'music:studio':action},audibleTracks,serialize,deserialize};
}

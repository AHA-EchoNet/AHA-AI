// RC21: deterministic harmonic composition in empty ranges.
export function createMusicStudioRC21(base){
 const keys={c:0,'c#':1,d:2,'d#':3,e:4,f:5,'f#':6,g:7,'g#':8,a:9,'a#':10,b:11};
 const patterns={melodi:[[0,3],[4,2],[7,1],[10,2],[14,2]],arpeggio:[[0,2],[2,2],[4,2],[6,2],[8,2],[10,2],[12,2],[14,2]],motmelodi:[[2,2],[8,3],[13,2]]};
 const instrument={melodi:'lead',arpeggio:'keys',motmelodi:'keys',akkorder:'pad'};
 const progressions={klassisk:{dur:[0,4,5,3],moll:[0,5,2,6]},filmisk:{dur:[0,5,3,4],moll:[0,3,5,4]},svevende:{dur:[0,1,3,4],moll:[0,2,3,6]}};
 const pc=n=>((n%12)+12)%12;
 function action(state,args){
  if(args?.type!=='compose-phrase')return base.actions['music:studio'](state,args);
  base.actions['music:studio'](state,{type:'tempo',bpm:state.bpm});
  const {kind,root,mode,from,to,progression='klassisk'}=args;
  if(!Object.hasOwn(instrument,kind)||!Object.hasOwn(keys,root)||!['dur','moll'].includes(mode)||!Number.isInteger(from)||!Number.isInteger(to)||from<1||to<from||to>(state.bars??1)||!Object.hasOwn(progressions,progression))throw Error('Ugyldig komposisjonsområde.');
  const scale=(mode==='dur'?[0,2,4,5,7,9,11]:[0,2,3,5,7,8,10]).map(n=>pc(n+keys[root]));
  const start=(from-1)*16,end=to*16,target=instrument[kind];
  let next=JSON.parse(JSON.stringify(state));
  if(!next.tracks.some(t=>t.instrument===target))next=base.actions['music:studio'](next,{type:'add-instrument',instrument:target}).state;
  const matches=next.tracks.filter(t=>t.instrument===target);
  if(matches.length!==1)throw Error('Velg et entydig instrument.');
  const track=matches[0],existing=track.notes??[];
  if(track.muted||track.gainDb<=-60||next.tracks.some(t=>t.solo)&&!track.solo)throw Error('Målsporet er ikke hørbart. Endre mute eller solo først.');
  if(existing.some(n=>n.step<end&&n.step+n.length>start))throw Error('Området inneholder allerede noter. Velg et tomt område; eksisterende noter overskrives ikke.');
  const notes=[],pad=state.tracks.filter(t=>t.instrument==='pad'&&!t.muted&&t.gainDb>-60);
  if(kind!=='akkorder'&&pad.length!==1)throw Error('Lag eller aktiver ett akkordspor først.');
  let previous=kind==='motmelodi'?67:72;
  const lead=state.tracks.filter(t=>t.instrument==='lead'&&!t.muted&&t.gainDb>-60).flatMap(t=>t.notes??[]);
  if(kind==='motmelodi'&&!lead.some(n=>n.step<end&&n.step+n.length>start))throw Error('Motmelodi krever en eksisterende lead-melodi i området.');
  for(let bar=from;bar<=to;bar++){
   const offset=(bar-1)*16;
   if(kind==='akkorder'){
    const degree=progressions[progression][mode][(bar-from)%4],intervals=mode==='dur'?[0,2,4,5,7,9,11]:[0,2,3,5,7,8,10];
    for(const k of [0,2,4]){const d=degree+k;notes.push({pitch:60+keys[root]+intervals[d%7]+12*Math.floor(d/7),step:offset,length:16,velocity:.65});}
    continue;
   }
   let index=0;
   for(const [pos,length] of patterns[kind]){
    const step=offset+pos;
    // Only use notes sustained by the actual harmony across the generated note.
    const chord=[...new Set((pad[0].notes??[]).filter(n=>n.step<=step&&n.step+n.length>=step+length).map(n=>pc(n.pitch)))];
    const tones=chord.filter(n=>scale.includes(n));
    if(tones.length<2)throw Error('Akkordene i takt '+bar+' dekker ikke frasen i valgt toneart. Kontroller akkordspor og toneart.');
    let candidates=Array.from({length:kind==='melodi'?25:25},(_,i)=>(kind==='melodi'?60:48)+i).filter(n=>tones.includes(pc(n)));
    if(kind==='motmelodi'){
     const active=lead.filter(n=>n.step<step+length&&n.step+n.length>step);
     candidates=candidates.filter(n=>active.every(m=>n<=m.pitch-5&&![0,1,6,11].includes(pc(m.pitch-n))));
     if(!candidates.length)continue;
    }
    let pitch;
    if(kind==='arpeggio'){const sorted=candidates.slice().sort((a,b)=>a-b);pitch=sorted[[0,2,4,2,1,3,5,3][index]%sorted.length];}
    else{const aim=previous+([0,3,-2,2,-3][index%5]);pitch=candidates.sort((a,b)=>Math.abs(a-aim)-Math.abs(b-aim)||a-b)[0];}
    notes.push({pitch,step,length,velocity:kind==='motmelodi'?.52:index===0?.82:.68});previous=pitch;index++;
   }
  }
  if(!notes.length)throw Error('Ingen passende noter i dette området.');
  const r=base.actions['music:studio'](next,{type:'notes',trackId:track.id,notes:[...existing,...notes]});
  return {state:r.state,explanation:`${kind}: ${notes.length} nye noter i ${root.toUpperCase()} ${mode}, takt ${from}–${to}, på ${target}. ${kind==='akkorder'?'Progresjon: '+progression+'.':'Bygger på eksisterende akkordtoner.'} Alle tidligere noter beholdes.`};
 }
 function propose({text,snapshot}){
  if(typeof text!=='string'||text.length>500||!Number.isSafeInteger(snapshot?.revision)||snapshot.revision<0)return {status:'clarify'};
  const s=text.normalize('NFC').toLowerCase().trim().replace(/\s+/g,' ').replace(/[.!]$/,'');
  const m=s.match(/^lag (melodi|arpeggio|motmelodi|akkorder) i ([a-g]#?) (dur|moll) i takt (\d+)(?:-(\d+))?(?: med (klassisk|filmisk|svevende) progresjon)?$/);
  if(!m)return base.propose({text,snapshot});
  if(m[6]&&m[1]!=='akkorder')return {status:'clarify',message:'Progresjon gjelder akkorder.'};
  try{const args={type:'compose-phrase',kind:m[1],root:m[2],mode:m[3],from:Number(m[4]),to:Number(m[5]??m[4]),progression:m[6]??'klassisk'};const r=action(snapshot.state,args);return {status:'proposal',action:'studio',args,expectedRevision:snapshot.revision,explanation:r.explanation};}catch(e){return {status:'clarify',message:e.message};}
 }
 return {...base,actions:{'music:studio':action},propose};
}

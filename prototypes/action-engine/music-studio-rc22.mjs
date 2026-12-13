// RC22: deterministic arrangement shaping, with explicitly previewed rhythm and velocity edits.
export function createMusicStudioRC22(base,{maxBars=16}={}){
 const profiles=[
  {id:'club',name:'Klubboppbygging',command:'Form arrangementet som klubboppbygging'},
  {id:'cinematic',name:'Filmisk utvikling',command:'Form arrangementet som filmisk utvikling'},
  {id:'gentle',name:'Rolig utvikling',command:'Form arrangementet som rolig utvikling'}
 ];
 const clone=x=>JSON.parse(JSON.stringify(x));
 const drums=['kick','snare','hat','perc'];
 function structure(bars){
  if(!Number.isInteger(bars)||bars<8||bars>maxBars)throw Error('Dramaturgi krever 8–'+maxBars+' takter.');
  const intro=Math.max(1,Math.floor(bars/4)),breakdown=Math.max(1,Math.floor(bars/8)),outro=1,build=1,drop=Math.max(2,Math.floor(bars/4)),verse=bars-intro-breakdown-outro-build-drop;
  return [...Array(intro).fill('intro'),...Array(verse).fill('vers'),...Array(breakdown).fill('breakdown'),...Array(build).fill('oppbygging'),...Array(drop).fill('refreng'),...Array(outro).fill('outro')];
 }
 function inspect(state){
  base.actions['music:studio'](state,{type:'tempo',bpm:state.bpm});
  const audible=base.audibleTracks(state),bars=state.bars??1;
  return Array.from({length:bars},(_,i)=>{
   const start=i*16,end=start+16;
   let hits=0,notes=0,velocity=0;
   for(const t of audible){
    if(drums.includes(t.instrument))hits+=base.stepsFor(t,i+1).reduce((n,x)=>n+x,0);
    else for(const n of t.notes??[])if(n.step<end&&n.step+n.length>start){notes++;velocity+=n.velocity;}
   }
   return {bar:i+1,section:state.sections?.[i]??'vers',hits,notes,meanVelocity:notes?velocity/notes:null};
  });
 }
 function action(state,args){
  if(args?.type!=='shape-arrangement')return base.actions['music:studio'](state,args);
  base.actions['music:studio'](state,{type:'tempo',bpm:state.bpm});
  const profile=profiles.find(p=>p.id===args.profile);if(!profile)throw Error('Ukjent dramaturgisk profil.');
  if(state.tracks.some(t=>t.solo===true))throw Error('Slå av solo før du former arrangementet.');
  const stages=structure(state.bars??1),next=clone(state),audible=new Set(base.audibleTracks(state).map(t=>t.id));
  const before=inspect(state);let drumChanges=0,velocityChanges=0;
  next.sections=stages.map(x=>x==='oppbygging'?'vers':x);
  const factors=profile.id==='club'?{intro:.68,vers:.9,breakdown:.63,oppbygging:.88,refreng:1.1,outro:.7}:profile.id==='cinematic'?{intro:.65,vers:.85,breakdown:.7,oppbygging:1,refreng:1.15,outro:.6}:{intro:.85,vers:.95,breakdown:.8,oppbygging:.95,refreng:1.03,outro:.8};
  for(const t of next.tracks){
   if(!audible.has(t.id))continue;
   const original=state.tracks.find(x=>x.id===t.id);
   if(drums.includes(t.instrument)){
    for(let i=0;i<stages.length;i++){
     const stage=stages[i],old=base.stepsFor(original,i+1),steps=[...old],active=old.flatMap((v,k)=>v?[k]:[]);
     if(!active.length)continue;
     if(stage==='intro'||stage==='outro'||stage==='breakdown'){
      const ratio=profile.id==='gentle'?.65:stage==='breakdown'?.25:.5;
      const keep=Math.max(stage==='breakdown'&&profile.id!=='gentle'?0:1,Math.ceil(active.length*ratio));
      const retained=new Set(Array.from({length:keep},(_,k)=>active[Math.floor(k*active.length/keep)]));
      for(const k of active)if(!retained.has(k))steps[k]=0;
     }
     if(stage==='oppbygging'&&['hat','snare'].includes(t.instrument)){
      for(const k of (profile.id==='club'?[12,13,14,15]:profile.id==='cinematic'?[14,15]:[15]))steps[k]=1;
     }
     if(stage==='refreng'&&t.instrument==='hat'&&profile.id==='club')for(const k of [2,6,10,14])steps[k]=1;
     if(steps.some((x,k)=>x!==old[k])){t.variations={...t.variations,[i+1]:steps};drumChanges++;}
    }
   }else if(Array.isArray(t.notes)){
    t.notes=t.notes.map(n=>{const stage=stages[Math.floor(n.step/16)],velocity=Math.min(1,Math.max(.01,Math.round(n.velocity*factors[stage]*10000)/10000));if(velocity!==n.velocity)velocityChanges++;return {...n,velocity};});
   }
  }
  const validated=base.deserialize(base.serialize(next)),after=inspect(validated);
  const summary=stages.map((s,i)=>`Takt ${i+1} ${s}: ${before[i].hits} → ${after[i].hits} trommeslag`).join('\n');
  return {state:validated,explanation:`${profile.name}: former eksisterende arrangement. Endrer ${drumChanges} trommespor-takter og anslagsstyrken på ${velocityChanges} noter. Ingen meloditoner, notelengder, spor, tempo eller automatiseringspunkter slettes. Trommemønstre og seksjonsmarkører kan endres etter godkjenning.\n${summary}`};
 }
 function propose({text,snapshot}){
  if(typeof text!=='string'||text.length>500||!Number.isSafeInteger(snapshot?.revision)||snapshot.revision<0)return {status:'clarify'};
  const normalized=text.normalize('NFC').toLowerCase().trim().replace(/\s+/g,' ').replace(/[.!]$/,'');
  const profile=profiles.find(p=>p.command.toLowerCase()===normalized);if(!profile)return base.propose({text,snapshot});
  try{const args={type:'shape-arrangement',profile:profile.id},r=action(snapshot.state,args);return {status:'proposal',action:'studio',args,expectedRevision:snapshot.revision,explanation:r.explanation};}catch(e){return {status:'clarify',message:e.message};}
 }
 return {...base,actions:{'music:studio':action},propose,dramaturgyProfiles:()=>clone(profiles),arrangementEnergy:inspect};
}

// RC24: separate transition effects, preserving existing tracks.
export function createMusicStudioRC24(base){
 const kinds=['riser','sweep','impact'],clone=x=>JSON.parse(JSON.stringify(x));
 function validate(s){
  base.actions['music:studio'](s,{type:'tempo',bpm:s.bpm});
  if(s.transitions===undefined)return;
  if(!Array.isArray(s.transitions)||s.transitions.length>32)throw Error('invalid transitions');
  const seen=new Set();
  for(const e of s.transitions){
   if(!e||Object.keys(e).some(k=>!['kind','bar','gainDb'].includes(k))||!kinds.includes(e.kind)||!Number.isInteger(e.bar)||e.bar<1||e.bar>(s.bars??1)||!Number.isFinite(e.gainDb)||e.gainDb< -48||e.gainDb> -6)throw Error('invalid transition');
   const key=e.kind+':'+e.bar;if(seen.has(key))throw Error('duplicate transition');seen.add(key);
  }
 }
 function transitionsAt(s,step){
  if(s.tracks.some(t=>t.solo===true)||step%16!==0)return [];
  return (s.transitions??[]).filter(e=>(e.bar-1)*16===step).map(e=>({...e,duration:e.kind==='impact'?Math.min(.8,60/s.bpm*4):60/s.bpm*4}));
 }
 function action(state,args){
  validate(state);
  if(args?.type==='bars'&&(state.transitions??[]).some(e=>e.bar>args.bars))throw Error('Overgangseffekter ligger utenfor det kortere arrangementet.');
  if(!['transition','transition-plan'].includes(args?.type)){
   const r=base.actions['music:studio'](state,args);
   if(args?.type==='shape-arrangement'&&state.transitions!==undefined)r.state.transitions=clone(state.transitions);
   validate(r.state);return r;
  }
  const next=clone(state),events=next.transitions??[];
  if(args.type==='transition'){
   if(!kinds.includes(args.kind)||!Number.isInteger(args.bar)||args.bar<1||args.bar>(state.bars??1)||!(args.gainDb===null||Number.isFinite(args.gainDb)&&args.gainDb>=-48&&args.gainDb<=-6))throw Error('Ugyldig overgangseffekt.');
   next.transitions=events.filter(e=>e.kind!==args.kind||e.bar!==args.bar);
   if(args.gainDb!==null)next.transitions.push({kind:args.kind,bar:args.bar,gainDb:args.gainDb});
  }else{
   if(!['diskret','drivende'].includes(args.style))throw Error('Ukjent overgangsstil.');
   const sections=state.sections??[],added=[];
   for(let i=1;i<sections.length;i++)if(sections[i]!==sections[i-1]){
    const bar=i+1;
    if(sections[i]==='refreng'){added.push({kind:'riser',bar:bar-1,gainDb:args.style==='drivende'?-14:-24},{kind:'impact',bar,gainDb:args.style==='drivende'?-16:-26});}
    else if(sections[i]==='breakdown'||sections[i]==='outro')added.push({kind:'sweep',bar,gainDb:args.style==='drivende'?-18:-28});
   }
   next.transitions=[...events];for(const e of added)if(!next.transitions.some(x=>x.kind===e.kind&&x.bar===e.bar))next.transitions.push(e);
  }
  next.transitions.sort((a,b)=>a.bar-b.bar||a.kind.localeCompare(b.kind));
  if(!next.transitions.length)delete next.transitions;
  validate(next);
  return {state:next,explanation:args.type==='transition'?`${args.kind} i takt ${args.bar}: ${args.gainDb===null?'fjernet':args.gainDb+' dB'}. Øvrige spor beholdes.`:`Overgangsplan (${args.style}): ${(next.transitions??[]).length-events.length} nye effekter. Eksisterende effekter, noter og trommerytmer beholdes.`};
 }
 function propose({text,snapshot}){
  if(typeof text!=='string'||text.length>500||!Number.isSafeInteger(snapshot?.revision)||snapshot.revision<0)return {status:'clarify'};
  const normalized=text.normalize('NFC').toLowerCase().trim().replace(/\s+/g,' ').replace(/[.!]$/,'');
  const m=normalized.match(/^legg til (riser|sweep|impact) i takt (\d+) på (-?\d+(?:[,.]\d+)?) db$/),remove=normalized.match(/^fjern (riser|sweep|impact) i takt (\d+)$/),plan=normalized.match(/^lag (diskret|drivende) overgangsplan$/);
  if(!m&&!remove&&!plan){const r=base.propose({text,snapshot});if(r.status==='proposal')try{action(snapshot.state,r.args);}catch(e){return {status:'clarify',message:e.message};}return r;}
  try{
   const args=plan?{type:'transition-plan',style:plan[1]}:{type:'transition',kind:(m??remove)[1],bar:Number((m??remove)[2]),gainDb:remove?null:Number(m[3].replace(',','.'))};
   const r=action(snapshot.state,args);
   return JSON.stringify(r.state)===JSON.stringify(snapshot.state)?{status:'no-change',message:'Ingen nye overganger.'}:{status:'proposal',action:'studio',args,expectedRevision:snapshot.revision,explanation:r.explanation};
  }catch(e){return {status:'clarify',message:e.message};}
 }
 function serialize(s){validate(s);const p=JSON.parse(base.serialize(s));p.version=8;if(s.transitions!==undefined)p.state.transitions=clone(s.transitions);return JSON.stringify(p);}
 function deserialize(raw){if(typeof raw!=='string'||raw.length>1000000)throw Error('invalid project file');const p=JSON.parse(raw);if(p?.schema!=='aha-music-project'||![1,2,3,4,5,6,7,8].includes(p.version))throw Error('unsupported project file');if(p.version!==8)return base.deserialize(raw);validate(p.state);const s=base.deserialize(JSON.stringify({...p,version:7}));if(p.state.transitions!==undefined)s.transitions=clone(p.state.transitions);validate(s);return s;}
 return {...base,actions:{'music:studio':action},propose,serialize,deserialize,transitionsAt};
}

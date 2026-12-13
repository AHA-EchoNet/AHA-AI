// In-memory transaction coordinator for four actual FilmMaker adapters. Host owns authenticated actor, metadata snapshots and atomic compare-and-swap writes.
export function createFilmTeam({read,write,authorize,actions,copy,now=Date.now,ttlMs=300000}){
 if([read,write,authorize,copy,now].some(f=>typeof f!=='function')||!Number.isSafeInteger(ttlMs)||ttlMs<1)throw Error('invalid dependencies');
 const keys=['film:director-cue','film:camera-shots','film:lighting-shots','film:sound-mix'];
 const camera=['mode','lens','angle','height','distance','amount','x','y','z'];
 const lighting=['look','exposure','keyPower','fillPower','bounce','softness'];
 const pending=new Map(),receipts=new Map();let sequence=0;
 const has=(o,k)=>Object.hasOwn(o,k);
 function permitted(key,p){
  const [a,b,c,d,e]=p;
  if(key==='film:director-cue')return a==='scene'&&((p.length===2&&b==='blocking')||(p.length===4&&b==='lines'&&/^\d+$/.test(c)&&['direction','gestureA','gestureB','motion'].includes(d)));
  if(key==='film:camera-shots')return a==='scene'&&b==='lines'&&/^\d+$/.test(c)&&((p.length===4&&d==='camera')||(p.length===5&&d==='cameraSetup'&&camera.includes(e)));
  if(key==='film:lighting-shots')return a==='scene'&&b==='lines'&&/^\d+$/.test(c)&&p.length===5&&d==='cameraSetup'&&lighting.includes(e);
  if(key==='film:sound-mix')return (a==='mix'&&((p.length===2&&['master','cue'].includes(b))||(p.length===3&&['room','pulse','effect'].includes(b)&&['level','mute'].includes(c))))||(a==='recordings'&&p.length===3&&['A','B'].includes(b)&&['level','mute'].includes(c));
  return false;
 }
 function diff(a,b,path=[],out=[]){
  if(Object.is(a,b))return out;
  if(a!==null&&b!==null&&typeof a==='object'&&typeof b==='object'&&Array.isArray(a)===Array.isArray(b)){
   const ak=Object.keys(a),bk=Object.keys(b);
   if(ak.length!==bk.length||ak.some(k=>!has(b,k)))throw Error('structural change not allowed');
   for(const k of ak)diff(a[k],b[k],[...path,k],out);
  }else{
   if(typeof a==='object'||typeof b==='object'||typeof a==='undefined'||typeof b==='undefined')throw Error('structural change not allowed');
   out.push({path,before:a,after:b});
  }
  return out;
 }
 function contextFor(actor,project){
  if(typeof actor!=='string'||!actor||typeof project!=='string'||!project)throw Error('invalid identity');
  return {world:'film',project};
 }
 function allowed(actor,context,steps){
  if(authorize(actor,'film:team',context)!==true)throw Error('forbidden team');
  for(const s of steps)if(authorize(actor,s.key,context)!==true)throw Error('forbidden specialist');
 }
 function sweep(){const t=now();for(const map of [pending,receipts])for(const [id,p] of map)if(p.expiresAt<=t)map.delete(id);}
 function preview({actor,project,expectedRevision,steps}){
  sweep();const context=contextFor(actor,project);
  if(!Number.isSafeInteger(expectedRevision)||expectedRevision<0||expectedRevision>=Number.MAX_SAFE_INTEGER)throw Error('invalid revision');
  if(!Array.isArray(steps)||!steps.length||steps.length>8||steps.some(s=>!keys.includes(s?.key)||!has(actions,s.key)||typeof actions[s.key]!=='function'))throw Error('unsupported specialist');
  const plan=copy(steps);allowed(actor,context,plan);
  if(pending.size>=100)throw Error('pending limit');
  const snap=copy(read(context));if(snap?.revision!==expectedRevision||!snap.state)throw Error('stale context');
  let state=copy(snap.state);const touched=new Set(),changes=[],notes=[];
  for(const s of plan){
   const r=actions[s.key](copy(state),copy(s.args));
   if(!r?.state||typeof r.explanation!=='string')throw Error('invalid specialist result');
   const delta=diff(state,r.state);
   if(!delta.length)throw Error('empty specialist result');
   for(const c of delta){
    const path=JSON.stringify(c.path);
    if(!permitted(s.key,c.path))throw Error('specialist exceeded scope');
    if(touched.has(path))throw Error('conflicting edits');
    touched.add(path);changes.push({...c,specialist:s.key});
   }
   notes.push({specialist:s.key,explanation:r.explanation});state=copy(r.state);
  }
  const id=String(++sequence);
  pending.set(id,{actor,context,steps:plan,revision:expectedRevision,before:snap.state,after:state,expiresAt:now()+ttlMs});
  return {id,revision:expectedRevision,changes:copy(changes),notes:copy(notes),status:'preview',caveat:'Samlet forslag til innstillinger; vurder bilde og lyd i FilmWorks avspilling.'};
 }
 function apply({actor,id}){
  sweep();const p=pending.get(id);
  if(!p||p.actor!==actor)throw Error('invalid proposal');
  allowed(actor,p.context,p.steps);
  if(receipts.size>=100)throw Error('receipt limit');
  if(write(p.context,p.revision,copy(p.after))!==true)throw Error('stale proposal');
  pending.delete(id);receipts.set(id,{...p,expiresAt:now()+ttlMs});
  return {id,applied:true,revision:p.revision+1};
 }
 function undo({actor,id}){
  sweep();const p=receipts.get(id);
  if(!p||p.actor!==actor)throw Error('invalid receipt');
  allowed(actor,p.context,p.steps);
  if(write(p.context,p.revision+1,copy(p.before))!==true)throw Error('stale receipt');
  receipts.delete(id);return {id,undone:true,revision:p.revision+2};
 }
 function discard({actor,id}){sweep();const p=pending.get(id);if(!p||p.actor!==actor)throw Error('invalid proposal');pending.delete(id);return {discarded:true};}
 return {preview,apply,undo,discard};
}
export function creativePlan({state,index,role,text}){
 if(typeof text!=='string'||text.length>250||!Number.isInteger(index)||!['A','B'].includes(role))return {status:'clarify'};
 const l=state?.scene?.lines?.[index];
 if(!l||l.role!==role||!l.cameraSetup)return {status:'clarify',message:'Velg aktiv skuespiller og klipp.'};
 const t=text.normalize('NFC').toLocaleLowerCase('nb-NO').trim().replace(/\s+/gu,' ').replace(/[.!]$/u,'');
 const recipes={
  'gjør scenen mer intens, men ikke overdriv':{direction:'guarded',camera:{camera:role,mode:'push',lens:50,amount:.25,distance:1.6},lighting:{fillPower:.35,softness:.75}},
  'gjør scenen roligere':{direction:'neutral',camera:{mode:'locked',amount:0},lighting:{softness:1,fillPower:.65}},
  'skap en kjølig og distansert stemning':{direction:'guarded',camera:{camera:'wide',mode:'locked',lens:28,distance:3.9},lighting:{look:'cool',fillPower:.3,exposure:-.25}}
 };
 if(!Object.hasOwn(recipes,t))return {status:'clarify',message:'Instruksjonen krever fri språktolkning eller en annen fagassistent.'};
 const recipe=recipes[t],steps=[];
 if(l.direction!==recipe.direction)steps.push({key:'film:director-cue',args:{index,role,field:'direction',value:recipe.direction}});
 for(const [key,patch] of [['film:camera-shots',recipe.camera],['film:lighting-shots',recipe.lighting]]){
  const delta=Object.fromEntries(Object.entries(patch).filter(([k,v])=>(k==='camera'?l.camera:l.cameraSetup[k])!==v));
  if(Object.keys(delta).length)steps.push({key,args:{edits:[{index,patch:delta}]}});
 }
 return {status:steps.length?'plan':'no-change',steps,interpretation:'Foreslått kunstnerisk løsning, ikke en måling av intensitet eller kvalitet.'};
}

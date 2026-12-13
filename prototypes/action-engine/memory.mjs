// In-memory prototype. Host authenticates users; no automatic transcript capture.
export function createMemory({authorize,now=Date.now,limit=100}){
 if(typeof authorize!=='function'||typeof now!=='function'||!Number.isSafeInteger(limit)||limit<1)throw Error('invalid configuration');
 const worlds=['film','fm','music','history','civication','art','writing'];
 const kinds=['preference','project-note','learning-goal','next-step'];
 const owners=new Map();let seq=0;
 function guard(actor,owner){if(typeof owner!=='string'||!owner||actor!==owner||authorize(actor,'memory:manage',{owner})!==true)throw Error('forbidden');}
 function scope(world,project){if(!worlds.includes(world)||typeof project!=='string'||!project.trim()||project.length>100)throw Error('invalid scope');}
 function active(owner){const p=owners.get(owner);if(!p)throw Error('consent required');return p;}
 function clock(){const t=now();if(!Number.isSafeInteger(t)||t<0)throw Error('invalid clock');return t;}
 function prune(p,t){for(const [id,m] of p)if(m.expiresAt<=t)p.delete(id);}
 function consent({actor,owner,enabled}){guard(actor,owner);if(typeof enabled!=='boolean')throw Error('invalid consent');if(!enabled)owners.delete(owner);else if(!owners.has(owner))owners.set(owner,new Map());return {enabled};}
 function remember({actor,owner,world,project,kind,text,shareAcrossWorlds=false,ttlDays=30,confirmed=false}){
  guard(actor,owner);scope(world,project);const p=active(owner);
  if(confirmed!==true)throw Error('confirmation required');
  if(!kinds.includes(kind)||typeof text!=='string'||!text.trim()||text.length>500||typeof shareAcrossWorlds!=='boolean'||!Number.isInteger(ttlDays)||ttlDays<1||ttlDays>365)throw Error('invalid memory');
  if(shareAcrossWorlds&&kind!=='preference'&&kind!=='learning-goal')throw Error('project memory cannot be shared');
  const t=clock();prune(p,t);if(p.size>=limit)throw Error('memory limit');
  const m={id:String(++seq),world,project,kind,text:text.trim(),shareAcrossWorlds,createdAt:t,expiresAt:t+ttlDays*86400000};
  p.set(m.id,m);return {...m};
 }
 function recall({actor,owner,world,project,includeShared=false}){
  guard(actor,owner);scope(world,project);
  if(typeof includeShared!=='boolean')throw Error('invalid shared flag');
  const p=owners.get(owner);if(!p)return [];
  prune(p,clock());
  return [...p.values()].filter(m=>(m.world===world&&m.project===project)||(includeShared&&m.shareAcrossWorlds)).map(m=>({...m}));
 }
 function forget({actor,owner,id}){guard(actor,owner);return {removed:owners.get(owner)?.delete(id)||false};}
 function exportAll({actor,owner}){guard(actor,owner);const p=owners.get(owner);if(!p)return {enabled:false,entries:[]};prune(p,clock());return {enabled:true,entries:[...p.values()].map(m=>({...m}))};}
 return {consent,remember,recall,forget,exportAll};
}

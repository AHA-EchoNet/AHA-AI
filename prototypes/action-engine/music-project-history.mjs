// RC27: local-only project history and recovery. No remote storage.
export function createProjectHistory({serialize,deserialize,maxEntries=30,maxChars=8000000}){
 if(typeof serialize!=='function'||typeof deserialize!=='function'||!Number.isInteger(maxEntries)||maxEntries<1||!Number.isInteger(maxChars)||maxChars<1)throw Error('invalid history configuration');
 let past=[],future=[];
 const snapshot=state=>{const raw=serialize(state);if(typeof raw!=='string'||raw.length>maxChars)throw Error('project history size limit');return raw;};
 const trim=()=>{while(past.length+future.length>maxEntries||[...past,...future].reduce((n,x)=>n+x.length,0)>maxChars){if(past.length)past.shift();else future.shift();}};
 function record(before,after){const a=snapshot(before),b=snapshot(after);if(a===b)return false;past.push(a);future=[];trim();return true;}
 function move(current,source,destination){if(!source.length)return null;const raw=snapshot(current),next=deserialize(source.at(-1));source.pop();destination.push(raw);trim();return next;}
 return {record,undo:current=>move(current,past,future),redo:current=>move(current,future,past),clear(){past=[];future=[];},counts:()=>({undo:past.length,redo:future.length})};
}
export function createLocalProjectStore({storage,serialize,deserialize,key='aha-studios-recovery-v1',now=()=>new Date().toISOString()}){
 const max=1000000;
 function read(){
  try{const raw=storage.getItem(key);if(raw===null)return {status:'empty'};if(raw.length>max+512)throw Error('recovery size limit');const p=JSON.parse(raw);if(p?.version!==1||typeof p.savedAt!=='string'||typeof p.project!=='string'||p.project.length>max)throw Error('invalid recovery');return {status:'saved',savedAt:p.savedAt,state:deserialize(p.project)};}catch(e){return {status:'unavailable',message:e.message};}
 }
 function save(state){try{const project=serialize(state);if(project.length>max)throw Error('project too large');const savedAt=now();storage.setItem(key,JSON.stringify({version:1,savedAt,project}));return {status:'saved',savedAt};}catch(e){return {status:'unavailable',message:e.message};}}
 function clear(){try{storage.removeItem(key);return {status:'empty'};}catch(e){return {status:'unavailable',message:e.message};}}
 return {read,save,clear};
}

export function createNamedProjectLibrary({storage,serialize,deserialize,key='aha-studios-library-v1',now=()=>new Date().toISOString()}){
 const maxChars=2000000,maxEntries=5;
 function read(){
  const raw=storage.getItem(key);if(raw===null)return [];
  if(raw.length>maxChars)throw Error('library size limit');
  const data=JSON.parse(raw);
  if(data?.version!==1||!Array.isArray(data.entries)||data.entries.length>maxEntries)throw Error('invalid library');
  const names=new Set();
  for(const e of data.entries){if(typeof e?.name!=='string'||!e.name.trim()||e.name.length>60||names.has(e.name)||typeof e.savedAt!=='string'||typeof e.project!=='string'||e.project.length>1000000)throw Error('invalid library entry');names.add(e.name);deserialize(e.project);}
  return data.entries;
 }
 const attempt=fn=>{try{return fn();}catch(e){return {status:'unavailable',message:e.message};}};
 function write(entries){const raw=JSON.stringify({version:1,entries});if(entries.length>maxEntries||raw.length>maxChars)throw Error('Biblioteket er fullt. Fjern en eldre versjon eller lagre prosjektfil.');storage.setItem(key,raw);}
 function list(){return attempt(()=>({status:'ok',entries:read().map(({name,savedAt})=>({name,savedAt}))}));}
 function save(name,state){return attempt(()=>{name=typeof name==='string'?name.trim():'';if(!name||name.length>60)throw Error('Oppgi et navn på 1–60 tegn.');const entries=read();if(entries.some(e=>e.name===name))return {status:'exists'};const project=serialize(state);if(project.length>1000000)throw Error('project too large');entries.push({name,savedAt:now(),project});write(entries);return {status:'saved'};});}
 function open(name){return attempt(()=>{const entry=read().find(e=>e.name===name);return entry?{status:'opened',state:deserialize(entry.project)}:{status:'missing'};});}
 function remove(name){return attempt(()=>{const entries=read(),next=entries.filter(e=>e.name!==name);if(next.length===entries.length)return {status:'missing'};write(next);return {status:'removed'};});}
 return {list,save,open,remove};
}

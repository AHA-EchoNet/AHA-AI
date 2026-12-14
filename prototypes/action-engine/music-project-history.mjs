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

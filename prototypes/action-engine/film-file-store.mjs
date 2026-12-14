// Private, single-directory Node pilot. Project and journal share one atomic file.
import {mkdirSync,readFileSync,writeFileSync,renameSync,unlinkSync,openSync,closeSync,fsyncSync} from "node:fs";
import {resolve,join} from "node:path";
import {createHash,randomUUID} from "node:crypto";
const validId=x=>typeof x==="string"&&x.trim().length>0&&x.length<=128;
const validRev=x=>Number.isSafeInteger(x)&&x>=0&&x<Number.MAX_SAFE_INTEGER;
const clone=x=>JSON.parse(JSON.stringify(x));
const maxBytes=8*1024*1024;
export function createFilmFileStore({directory}){
 if(typeof directory!=="string"||!directory.trim())throw Error("invalid directory");
 const root=resolve(directory);mkdirSync(root,{recursive:true,mode:0o700});
 function files(c){
  if(c?.world!=="film"||!validId(c.project))throw Error("invalid project");
  const name=createHash("sha256").update(c.project).digest("hex");
  return {file:join(root,name+".json"),lock:join(root,name+".lock")};
 }
 function inspect(c){
  const {file}=files(c);
  let raw;try{raw=readFileSync(file);}catch(e){if(e.code==="ENOENT")return null;throw e;}
  if(raw.length>maxBytes)throw Error("project size limit");
  const p=JSON.parse(raw.toString("utf8"));
  if(p?.format!==1||p.project!==c.project||!validRev(p.revision)||!p.state||typeof p.state!=="object"||Array.isArray(p.state)||p.history?.project!==c.project||!validRev(p.history.version)||!Array.isArray(p.history.entries)||p.history.entries.length>100)throw Error("invalid project file");
  return p;
 }
 function locked(c,fn){
  const {lock}=files(c);
  let fd;try{fd=openSync(lock,"wx",0o600);}catch(e){if(e.code==="EEXIST")return false;throw e;}
  try{return fn();}finally{try{closeSync(fd);}finally{unlinkSync(lock);}}
 }
 function persist(c,p){
  const {file}=files(c),raw=JSON.stringify(p);
  if(Buffer.byteLength(raw)>maxBytes)throw Error("project size limit");
  const tmp=file+"."+randomUUID()+".tmp";let fd;
  try{
   fd=openSync(tmp,"wx",0o600);writeFileSync(fd,raw,"utf8");fsyncSync(fd);closeSync(fd);fd=undefined;
   renameSync(tmp,file);
  }finally{
   if(fd!==undefined)closeSync(fd);
   try{unlinkSync(tmp);}catch(e){if(e.code!=="ENOENT")throw e;}
  }
  return true;
 }
 function initialize(c,state){
  if(!state||typeof state!=="object"||Array.isArray(state))throw Error("invalid state");
  return locked(c,()=>inspect(c)?false:persist(c,{format:1,project:c.project,revision:0,state:clone(state),history:{project:c.project,version:0,entries:[]}}));
 }
 function requireProject(c){const p=inspect(c);if(!p)throw Error("unknown project");return p;}
 function read(c){const p=requireProject(c);return {world:"film",project:p.project,revision:p.revision,state:clone(p.state)};}
 function write(c,expected,state){
  if(!validRev(expected)||!state||typeof state!=="object"||Array.isArray(state))throw Error("invalid write");
  return locked(c,()=>{const p=requireProject(c);if(p.revision!==expected||!validRev(expected+1))return false;return persist(c,{...p,revision:expected+1,state:clone(state)});});
 }
 function readHistory(c){return clone(requireProject(c).history);}
 function writeHistory(c,expected,next,expectedProject){
  if(!validRev(expected)||!validRev(expected+1)||!validRev(expectedProject)||next?.project!==c.project||next.version!==expected+1||!Array.isArray(next.entries)||next.entries.length>100)throw Error("invalid history");
  return locked(c,()=>{
   const p=requireProject(c);
   if(p.revision!==expectedProject||p.history.version!==expected||next.entries.length!==p.history.entries.length+1)return false;
   if(JSON.stringify(next.entries.slice(0,-1))!==JSON.stringify(p.history.entries)||next.entries.at(-1)?.plan?.project!==c.project||next.entries.at(-1)?.plan?.revision!==expectedProject)return false;
   return persist(c,{...p,history:clone(next)});
  });
 }
 return {initialize,read,write,readHistory,writeHistory};
}

// Loopback-only demo host. No external network, uploads, model calls or production data.
import {createServer} from "node:http";
import {readFileSync} from "node:fs";
import {randomBytes} from "node:crypto";
import {createFilmFileStore} from "./film-file-store.mjs";
import {createFilmWorkspace} from "./film-workspace.mjs";
import {createFilmLanguage} from "./film-language.mjs";
import {createFilmTeam} from "./film-team.mjs";
import {createDirectorAssistant} from "./film-director.mjs";
import {createCameraAssistant} from "./film-camera.mjs";
import {createLightingAssistant} from "./film-lighting.mjs";
import {createScriptAssistant} from "./film-script.mjs";
import {filmJournalCommand} from "./film-revision-journal.mjs";
const copy=x=>x===undefined?undefined:JSON.parse(JSON.stringify(x));
const catalog=ids=>ids.map(id=>({id}));
const context={world:"film",project:"private-film-demo"},actor="local-director";
export function demoFilmState(){
 const setup={mode:"locked",lens:50,angle:0,height:0,distance:1.4,amount:.4,x:0,y:1.5,z:3,look:"warm",exposure:0,keyPower:.7,fillPower:.5,bounce:.2,softness:.85};
 const lines=[["A","Hvor var du?"],["B","Jeg vil ikke fortelle det."],["A","Jeg vet ikke hva jeg skal gjøre."],["B","Jeg har bestemt meg."]].map(([role,text],i)=>({role,text,duration:3,direction:"inherit",camera:i===0?"wide":role,cameraSetup:{...setup,lens:i===0?28:50},gestureA:"none",gestureB:"none",motion:"hold"}));
 return {activeSceneId:"s1",script:{sceneIds:["s1","s2"],characterIds:["maria","jon"],draftNumber:1},scenes:[{id:"s1",title:"Nøkkelen",functionId:"conflict",characterIds:["maria","jon"],pacing:50,conflictLevel:65,emotionalWeight:65},{id:"s2",title:"Avreisen",functionId:"resolution",characterIds:["maria","jon"],pacing:30,conflictLevel:30,emotionalWeight:80}],scene:{title:"Nøkkelen",blocking:"dialogue",A:{direction:"neutral"},B:{direction:"neutral"},lines}};
}
export function createFilmPilot({directory}){
 const store=createFilmFileStore({directory});
 store.initialize(context,demoFilmState());
 const actions=new Set(["film:workspace","film:team","film:analysis:read",...["script","director","camera","lighting","editing","sound","post"].map(k=>"film:analysis:"+k),"film:revision-history:read","film:revision-history:write","film:director-cue","film:camera-shots","film:lighting-shots","film:script-scene"]);
 const authorize=(a,key,c)=>a===actor&&c.world===context.world&&c.project===context.project&&actions.has(key);
 const director=createDirectorAssistant({directions:catalog(["neutral","guarded","curious","uneasy","resolved"]),gestures:catalog(["none","nervous","anger","uncertain","listen","calm"]),motions:catalog(["hold","wave"]),blocking:catalog(["dialogue","distance","confrontation"]),copy});
 const camera=createCameraAssistant({modes:catalog(["locked","follow","pan","push","pull","truck","arc","manual"]),lenses:[24,28,35,50,70,85],copy});
 const lighting=createLightingAssistant({looks:catalog(["original","warm","cool","noir","soft"]),copy});
 const script=createScriptAssistant({sceneFunctions:[{id:"conflict",purpose:"Konflikt"},{id:"resolution",purpose:"Forløsning"}],clone:copy});
 const unavailable=()=>{throw Error("Fagområdet er ikke koblet til i denne piloten.");},adapters={director,camera,lighting,script,mentor:{advise:unavailable}};
 for(const [k,id] of Object.entries({editing:"editing-timeline",sound:"sound-mix",post:"post-decision"}))adapters[k]={propose:unavailable,actions:{["film:"+id]:unavailable}};
 const workspace=createFilmWorkspace({read:store.read,write:store.write,authorize,copy,teamFactory:createFilmTeam,adapters,journalStorage:store});
 const language=createFilmLanguage({read:store.read,authorize,workspace,adapters,copy});
 let pending=null,receipt=null;
 function snapshot(){const p=store.read(context);return {revision:p.revision,scene:p.state.scene,historyCount:store.readHistory(context).entries.length,pending:pending?.id||null,preview:pending?copy(pending.preview):null,undo:receipt?.id||null};}
 function run(body){
  if(!body||typeof body!=="object"||Array.isArray(body))throw Error("invalid request");
  const p=store.read(context);
  if(body.revision!==p.revision)throw Error("stale context");
  if(body.action==="request"){
   if(typeof body.text!=="string"||body.text.length>1200||!Number.isInteger(body.index)||!p.state.scene.lines[body.index])throw Error("invalid instruction");
   const mode=filmJournalCommand(body.text);
   if(["baseline","checkpoint"].includes(mode)&&body.confirmed!==true)return {status:"confirmation-required"};
   if(pending){try{workspace.discard({actor,id:pending.id});}catch{}pending=null;}
   const result=language.interpret({actor,project:context.project,revision:p.revision,text:body.text,index:body.index,role:p.state.scene.lines[body.index].role,sceneId:p.state.activeSceneId});
   if(result.status==="preview")pending={id:result.id,preview:copy(result)};
   return result;
  }
  if(body.action==="apply"||body.action==="discard"){
   if(!pending||body.id!==pending.id)throw Error("invalid proposal");
   if(body.action==="apply"&&body.confirmed!==true)throw Error("confirmation required");
   const result=body.action==="apply"?workspace.apply({actor,id:pending.id}):workspace.discard({actor,id:pending.id});
   if(body.action==="apply")receipt={id:pending.id};
   pending=null;return result;
  }
  if(body.action==="undo"){
   if(!receipt||body.id!==receipt.id||body.confirmed!==true)throw Error("invalid undo");
   if(pending){try{workspace.discard({actor,id:pending.id});}catch{}pending=null;}
   const result=workspace.undo({actor,id:receipt.id});receipt=null;return result;
  }
  throw Error("unknown action");
 }
 return {snapshot,run};
}
export async function startFilmPilot({directory,port=0}){
 const pilot=createFilmPilot({directory}),token=randomBytes(32).toString("hex");
 const html=readFileSync(new URL("./film-pilot.html",import.meta.url),"utf8");
 const script=readFileSync(new URL("./film-pilot-ui.mjs",import.meta.url),"utf8");
 const style=readFileSync(new URL("./film-pilot.css",import.meta.url),"utf8");
 let origin;
 const server=createServer(async(req,res)=>{
  const send=(status,type,body)=>{res.writeHead(status,{"Content-Type":type,"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer","Content-Security-Policy":"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"});res.end(body);};
  const json=(status,value)=>send(status,"application/json; charset=utf-8",JSON.stringify(value));
  if(req.headers.host!==new URL(origin).host)return json(403,{error:"invalid host"});
  if(req.method==="GET"&&req.url==="/")return send(200,"text/html; charset=utf-8",html.replace("__LOCAL_TOKEN__",token));
  if(req.method==="GET"&&req.url==="/film-pilot-ui.mjs")return send(200,"text/javascript; charset=utf-8",script);
  if(req.method==="GET"&&req.url==="/film-pilot.css")return send(200,"text/css; charset=utf-8",style);
  if(req.headers["x-film-token"]!==token)return json(403,{error:"invalid session"});
  if(req.method==="GET"&&req.url==="/api/state"){try{return json(200,pilot.snapshot());}catch{return json(409,{error:"Prosjektlageret kan ikke leses."});}}
  if(req.method!=="POST"||req.url!=="/api/action")return json(404,{error:"not found"});
  if(req.headers.origin!==origin||req.headers["content-type"]!=="application/json")return json(403,{error:"invalid origin"});
  try{
   const chunks=[];let length=0;
   for await(const chunk of req){length+=chunk.length;if(length>16384){json(413,{error:"request too large"});return;}chunks.push(chunk);}
   const result=pilot.run(JSON.parse(Buffer.concat(chunks).toString("utf8")));return json(200,{result,state:pilot.snapshot()});
  }catch(e){return json(409,{error:String(e.message).slice(0,200)});}
 });
 await new Promise((ok,fail)=>{server.once("error",fail);server.listen(port,"127.0.0.1",ok);});
 origin="http://127.0.0.1:"+server.address().port;
 return {origin,close:()=>new Promise((ok,fail)=>server.close(e=>e?fail(e):ok()))};
}

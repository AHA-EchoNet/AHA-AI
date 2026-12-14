import assert from "node:assert/strict";
import {parseSceneTeamCommand,planSceneTeam} from "./film-scene-team.mjs";
import {createDirectorAssistant} from "./film-director.mjs";
import {createCameraAssistant} from "./film-camera.mjs";
import {createLightingAssistant} from "./film-lighting.mjs";
import {createFilmTeam} from "./film-team.mjs";
import {createFilmWorkspace} from "./film-workspace.mjs";
import {createFilmLanguage} from "./film-language.mjs";
function checks({parseSceneTeamCommand,planSceneTeam,createDirectorAssistant,createCameraAssistant,createLightingAssistant,createFilmTeam,createFilmWorkspace,createFilmLanguage}){
 const copy=x=>x===undefined?undefined:JSON.parse(JSON.stringify(x)),eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error("mismatch "+JSON.stringify(a)+" != "+JSON.stringify(b));},ok=x=>{if(!x)throw Error("assertion failed");},throws=(fn,part)=>{try{fn();}catch(e){if(!String(e).includes(part))throw e;return;}throw Error("expected "+part);};
 const results=[],test=(name,fn)=>{try{fn();results.push({name,pass:true});}catch(e){results.push({name,pass:false,error:String(e)});}};
 const cmd="Bygg opp spenningen med regi, kamera og lys",calm="Gjør scenen roligere med regi, kamera og lys";
 const setup={mode:"follow",lens:35,distance:1.4,angle:0,height:0,amount:.6,x:0,y:1.5,z:3,look:"warm",exposure:.1,keyPower:.7,fillPower:.5,bounce:.35,softness:.85};
 const scene={title:"Den siste nøkkelen",lines:["A","B","A","B","A","B","A","B"].map((role,i)=>({role,text:"Replikk "+i,direction:"inherit",duration:3,camera:i===0?"wide":role,cameraSetup:{...setup,mode:i===3?"manual":i===4?"push":"follow"},gestureA:"none",gestureB:"none",motion:i===6?"walk":"hold"})),blocking:"dialogue"};
 const plan=(s=scene,text=cmd)=>planSceneTeam({scene:s,text});
 function fixture(input=scene){
  let state={scene:copy(input),mix:{master:.65},takes:[{id:"original"}]},revision=3,clock=0,denied=new Set(),reads=0,writes=0;
  const authorize=(actor,key,c)=>actor==="director"&&c.world==="film"&&c.project==="film-1"&&!denied.has(key);
  const read=()=>{reads++;return {state:copy(state),revision};};
  const write=(c,expected,next)=>{if(expected!==revision)return false;state=copy(next);revision++;writes++;return true;};
  const catalog=ids=>ids.map(id=>({id}));
  const director=createDirectorAssistant({directions:catalog(["neutral","guarded","curious","uneasy","resolved"]),gestures:catalog(["none","listen"]),motions:catalog(["hold","wave"]),blocking:catalog(["dialogue","distance"]),copy});
  const camera=createCameraAssistant({modes:catalog(["follow","locked","pan","push","pull","truck","arc","manual"]),lenses:[24,28,35,50,70,85],copy});
  const lighting=createLightingAssistant({looks:catalog(["original","warm","cool","noir","soft"]),copy});
  const forbidden=()=>{throw Error("unrelated adapter invoked");},adapters={director,camera,lighting,mentor:{advise:forbidden}};
  for(const [kind,key] of Object.entries({sound:"sound-mix",script:"script-scene",editing:"editing-timeline",post:"post-decision"}))adapters[kind]={propose:forbidden,actions:{["film:"+key]:forbidden}};
  const workspace=createFilmWorkspace({read,write,authorize,copy,teamFactory:createFilmTeam,adapters,now:()=>clock,ttlMs:100}),language=createFilmLanguage({read,authorize,workspace,adapters,copy});
  return {request:(text=cmd,extra={})=>language.interpret({actor:"director",project:"film-1",revision,text,...extra}),workspace,state:()=>copy(state),reads:()=>reads,writes:()=>writes,deny:k=>denied.add(k),advance:ms=>clock+=ms,edit:()=>{state.scene.lines[0].text+="!";revision++;},apply:id=>workspace.apply({actor:"director",id}),undo:id=>workspace.undo({actor:"director",id})};
 }
 test("both recipes recognized",()=>{eq(parseSceneTeamCommand(cmd).profile,"tension");eq(parseSceneTeamCommand(calm).profile,"calm");});
 test("case normalization and explicit locks",()=>eq(parseSceneTeamCommand(cmd.toUpperCase()+"; behold kameraet; behold dialogen.").preserve,["camera","dialogue"]));
 test("unknown suffix fails closed",()=>eq(parseSceneTeamCommand(cmd+"; endre alt").status,"clarify"));
 test("negated instruction not recognized",()=>eq(parseSceneTeamCommand("Ikke "+cmd),null));
 test("bounded eight-step plan",()=>{const p=plan();eq(p.steps.length,8);eq(p.deferredDirections,[5,6]);eq(p.steps.filter(s=>s.key==="film:director-cue").length,6);});
 test("actual three specialist scopes",()=>eq([...new Set(plan().steps.map(s=>s.key))],["film:director-cue","film:camera-shots","film:lighting-shots"]));
 test("manual and moving camera shots preserved",()=>{const p=plan();eq(p.protectedCameraShots,[4,7]);ok(p.steps.find(s=>s.key==="film:camera-shots").args.edits.every(e=>![3,6].includes(e.index)));});
 test("authored direction protected",()=>{const s=copy(scene);s.lines[0].direction="neutral";const p=plan(s);eq(p.preservedDirections,[1]);ok(!p.steps.some(e=>e.key==="film:director-cue"&&e.args.index===0));});
 test("tension and calm have contrasting light curves",()=>{const a=plan().steps.at(-1).args.edits,b=plan(scene,calm).steps.at(-1).args.edits;ok(a[0].patch.fillPower>a.at(-1).patch.fillPower);ok(b[0].patch.fillPower<b.at(-1).patch.fillPower);});
 test("locked camera and lighting omitted",()=>ok(plan(scene,cmd+"; behold kameraet; behold lyssettingen").steps.every(s=>s.key==="film:director-cue")));
 test("all three locked no change",()=>eq(plan(scene,cmd+"; behold kameraet; behold lyssettingen; behold skuespillerinstruksjonene").status,"no-change"));
 test("invalid scene blocked",()=>eq(plan({...scene,lines:[null]}).status,"clarify"));
 test("immutable planning",()=>{const before=copy(scene);plan();eq(scene,before);});
 test("full preview contains three specialists and no writes",()=>{const f=fixture(),before=f.state(),p=f.request();eq(p.scope,"whole-scene-team");eq(new Set(p.changes.map(c=>c.specialist)).size,3);eq(f.state(),before);eq(f.writes(),0);});
 test("apply changes only declared properties, one write",()=>{const f=fixture(),before=f.state(),p=f.request();f.apply(p.id);const after=f.state(),expected=copy(before);for(const c of p.changes){const host=c.path.slice(0,-1).reduce((o,k)=>o[k],expected);host[c.path.at(-1)]=c.after;}eq(after,expected);eq(f.writes(),1);});
 test("exact whole-scene undo",()=>{const f=fixture(),before=f.state(),p=f.request();f.apply(p.id);f.undo(p.id);eq(f.state(),before);eq(f.writes(),2);});
 test("locked camera untouched after apply",()=>{const f=fixture(),before=f.state(),p=f.request(cmd+"; behold kameraet");f.apply(p.id);eq(f.state().scene.lines.map(l=>[l.camera,l.cameraSetup.lens,l.cameraSetup.mode,l.cameraSetup.amount]),before.scene.lines.map(l=>[l.camera,l.cameraSetup.lens,l.cameraSetup.mode,l.cameraSetup.amount]));});
 test("no permission for unrequested locked specialist required",()=>{const f=fixture();f.deny("film:camera-shots");eq(f.request(cmd+"; behold kameraet").status,"preview");});
 test("permission denied before read",()=>{const f=fixture();f.deny("film:lighting-shots");throws(()=>f.request(),"forbidden");eq(f.reads(),0);});
 test("revoked permission blocks atomic commit",()=>{const f=fixture(),p=f.request();f.deny("film:lighting-shots");throws(()=>f.apply(p.id),"forbidden");eq(f.writes(),0);});
 test("stale preview preserves manual edit",()=>{const f=fixture(),p=f.request();f.edit();const before=f.state();throws(()=>f.apply(p.id),"stale proposal");eq(f.state(),before);});
 test("stale undo protects subsequent manual changes",()=>{const f=fixture(),p=f.request();f.apply(p.id);f.edit();const before=f.state();throws(()=>f.undo(p.id),"stale receipt");eq(f.state(),before);});
 test("expired preview blocked",()=>{const f=fixture(),p=f.request();f.advance(101);throws(()=>f.apply(p.id),"invalid proposal");eq(f.writes(),0);});
 test("old scene performance routing works",()=>{const f=fixture(),p=f.request("Bygg opp spenningen gjennom scenen");eq(p.scope,"whole-scene");eq(p.changes.length,8);});
 test("ordinary camera command works",()=>{const f=fixture(),p=f.request("Bruk 85 mm objektiv",{index:1,role:"B"});eq(p.status,"preview");eq(p.changes[0].after,85);});
 test("unknown preservation clause yields no writes",()=>{const f=fixture();eq(f.request(cmd+"; ukjent").status,"clarify");eq(f.reads(),0);eq(f.writes(),0);});
 return results;
}
for(const t of checks({parseSceneTeamCommand,planSceneTeam,createDirectorAssistant,createCameraAssistant,createLightingAssistant,createFilmTeam,createFilmWorkspace,createFilmLanguage})){assert.ok(t.pass,t.name+": "+t.error);console.log("PASS "+t.name);}

import assert from "node:assert/strict";
import {planScenePerformance,isScenePerformanceCommand} from "./film-scene-performance.mjs";
import {createDirectorAssistant} from "./film-director.mjs";
import {createFilmTeam} from "./film-team.mjs";
import {createFilmWorkspace} from "./film-workspace.mjs";
import {createFilmLanguage} from "./film-language.mjs";
function checks({planScenePerformance,isScenePerformanceCommand,createDirectorAssistant,createFilmTeam,createFilmWorkspace,createFilmLanguage}){
 const copy=x=>x===undefined?undefined:JSON.parse(JSON.stringify(x)),eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error("mismatch "+JSON.stringify(a)+" != "+JSON.stringify(b));},ok=x=>{if(!x)throw Error("assertion failed");},throws=(fn,part)=>{try{fn();}catch(e){if(!String(e).includes(part))throw e;return;}throw Error("expected "+part);};
 const results=[],test=(name,fn)=>{try{fn();results.push({name,pass:true});}catch(e){results.push({name,pass:false,error:String(e)});}};
 const cmd="Bygg opp spenningen gjennom scenen",scene={title:"Den siste nøkkelen",lines:["A","B","A","B","A","B"].map((role,i)=>({role,text:"Replikk "+i,direction:"inherit",duration:3,camera:role,cameraSetup:{lens:50},gestureA:"none",gestureB:"none",motion:"hold"})),blocking:"dialogue"};
 const plan=(s=scene,text=cmd)=>planScenePerformance({scene:s,text});
 function fixture(input=scene){
  let state={scene:copy(input),mix:{master:.65}},revision=3,clock=0,denied=new Set(),reads=0,writes=0;
  const authorize=(actor,key,c)=>actor==="director"&&c.world==="film"&&c.project==="film-1"&&!denied.has(key);
  const read=()=>{reads++;return {state:copy(state),revision};};
  const write=(c,expected,next)=>{if(expected!==revision)return false;state=copy(next);revision++;writes++;return true;};
  const catalog=ids=>ids.map(id=>({id}));
  const director=createDirectorAssistant({directions:catalog(["neutral","guarded","curious","uneasy","resolved"]),gestures:catalog(["none","listen"]),motions:catalog(["hold","wave"]),blocking:catalog(["dialogue","distance"]),copy});
  const forbidden=()=>{throw Error("unrelated adapter invoked");},adapters={director,mentor:{advise:forbidden}};
  for(const [kind,key] of Object.entries({camera:"camera-shots",lighting:"lighting-shots",sound:"sound-mix",script:"script-scene",editing:"editing-timeline",post:"post-decision"}))adapters[kind]={propose:forbidden,actions:{["film:"+key]:forbidden}};
  const workspace=createFilmWorkspace({read,write,authorize,copy,teamFactory:createFilmTeam,adapters,now:()=>clock,ttlMs:100}),language=createFilmLanguage({read,authorize,workspace,adapters,copy});
  return {request:(text=cmd,extra={})=>language.interpret({actor:"director",project:"film-1",revision,text,...extra}),workspace,state:()=>copy(state),reads:()=>reads,writes:()=>writes,deny:k=>denied.add(k),advance:ms=>clock+=ms,edit:()=>{state.scene.lines[0].text+="!";revision++;},apply:id=>workspace.apply({actor:"director",id}),undo:id=>workspace.undo({actor:"director",id})};
 }
 test("three exact named commands",()=>{for(const text of [cmd,"La begge skuespillerne gradvis bli roligere","La A bli mer besluttsom og B mer urolig"])ok(isScenePerformanceCommand(text));});
 test("negation and unknown not matched",()=>{ok(!isScenePerformanceCommand("Ikke "+cmd));ok(!isScenePerformanceCommand(cmd+" og endre manuset"));});
 test("role-specific opening middle and resolution",()=>eq(plan().steps.map(s=>s.args.value),["guarded","curious","uneasy","guarded","resolved","uneasy"]));
 test("explicit directions and silent action preserved",()=>{const s=copy(scene);s.lines[0].direction="neutral";s.lines[3].text=" ";const p=plan(s);eq(p.preserved,[1]);ok(p.steps.every(x=>![0,3].includes(x.args.index)));});
 test("no change when all authored",()=>eq(plan({...scene,lines:scene.lines.map(l=>({...l,direction:"resolved"}))}).status,"no-change"));
 test("malformed scene rejects",()=>eq(plan({...scene,lines:[null]}).status,"clarify"));
 test("eight edits bounded",()=>eq(plan({...scene,lines:[...scene.lines,...scene.lines.slice(0,2)]}).steps.length,8));
 test("case normalization",()=>ok(isScenePerformanceCommand("  BYGG OPP SPENNINGEN GJENNOM SCENEN! ")));
 test("preview across both roles never writes",()=>{const f=fixture(),before=f.state(),p=f.request();eq(p.scope,"whole-scene");eq(p.changes.length,6);eq(f.state(),before);eq(f.writes(),0);ok(p.changes.every(c=>c.path.at(-1)==="direction"));});
 test("atomic apply only changes directions",()=>{const f=fixture(),before=f.state(),p=f.request();f.apply(p.id);const after=f.state();eq(f.writes(),1);eq(after.scene.lines.map(l=>l.direction),["guarded","curious","uneasy","guarded","resolved","uneasy"]);for(let i=0;i<after.scene.lines.length;i++)after.scene.lines[i].direction=before.scene.lines[i].direction;eq(after,before);});
 test("undo restores exact original",()=>{const f=fixture(),before=f.state(),p=f.request();f.apply(p.id);f.undo(p.id);eq(f.state(),before);eq(f.writes(),2);});
 test("stale proposal cannot overwrite edited dialogue",()=>{const f=fixture(),p=f.request();f.edit();const edited=f.state();throws(()=>f.apply(p.id),"stale proposal");eq(f.state(),edited);eq(f.writes(),0);});
 test("stale undo preserves later manual edit",()=>{const f=fixture(),p=f.request();f.apply(p.id);f.edit();const edited=f.state();throws(()=>f.undo(p.id),"stale receipt");eq(f.state(),edited);});
 test("authorization before scene read",()=>{const f=fixture();f.deny("film:director-cue");throws(()=>f.request(),"forbidden");eq(f.reads(),0);});
 test("revoked permission prevents apply",()=>{const f=fixture(),p=f.request();f.deny("film:director-cue");throws(()=>f.apply(p.id),"forbidden");eq(f.writes(),0);});
 test("other actor cannot apply",()=>{const f=fixture(),p=f.request();throws(()=>f.workspace.apply({actor:"other",id:p.id}),"invalid proposal");eq(f.writes(),0);});
 test("expired preview cannot apply",()=>{const f=fixture(),p=f.request();f.advance(101);throws(()=>f.apply(p.id),"invalid proposal");eq(f.writes(),0);});
 test("discard cannot apply",()=>{const f=fixture(),p=f.request();f.workspace.discard({actor:"director",id:p.id});throws(()=>f.apply(p.id),"invalid proposal");eq(f.writes(),0);});
 test("whole sentence containing og not split",()=>{const f=fixture(),p=f.request("La A bli mer besluttsom og B mer urolig");eq(p.status,"preview");eq(p.changes.at(-2).after,"resolved");});
 test("negative instruction remains nonmutating",()=>{const f=fixture(),p=f.request("Ikke "+cmd);eq(p.status,"clarify");eq(f.writes(),0);});
 test("ordinary one-shot language remains compatible",()=>{const f=fixture(),p=f.request("Spill mer urolig",{index:0,role:"A"});eq(p.status,"preview");eq(p.changes.length,1);eq(p.changes[0].after,"uneasy");});
 return results;
}
for(const t of checks({planScenePerformance,isScenePerformanceCommand,createDirectorAssistant,createFilmTeam,createFilmWorkspace,createFilmLanguage})){assert.ok(t.pass,t.name+": "+t.error);console.log("PASS "+t.name);}

import assert from "node:assert/strict";
import {filmJournalCommand,compareFilmRevisionPlans} from "./film-revision-journal.mjs";
import {createScriptAssistant} from "./film-script.mjs";
import {createCameraAssistant} from "./film-camera.mjs";
import {createDirectorAssistant} from "./film-director.mjs";
import {createFilmTeam} from "./film-team.mjs";
import {createFilmWorkspace} from "./film-workspace.mjs";
import {createFilmLanguage} from "./film-language.mjs";
function checks({filmJournalCommand,compareFilmRevisionPlans,createScriptAssistant,createCameraAssistant,createDirectorAssistant,createFilmTeam,createFilmWorkspace,createFilmLanguage}){
 const copy=x=>x===undefined?undefined:JSON.parse(JSON.stringify(x)),eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error("mismatch "+JSON.stringify(a)+" != "+JSON.stringify(b));},ok=x=>{if(!x)throw Error("assertion failed");},throws=(fn,part)=>{try{fn();}catch(e){if(!String(e).includes(part))throw e;return;}throw Error("expected "+part);};
 const results=[],test=(name,fn)=>{try{fn();results.push({name,pass:true});}catch(e){results.push({name,pass:false,error:String(e)});}};
 const baseline="Registrer revisjonsgrunnlaget",compare="Kontroller forbedringene i filmen",checkpoint="Registrer ny revisjonskontroll",history="Vis filmens revisjonshistorikk";
 const line={role:"A",text:"Jeg vil bli her.",direction:"inherit",duration:3,camera:"A",cameraSetup:{lens:999,mode:"locked",distance:1.4,exposure:0,keyPower:.7,fillPower:.5,bounce:.2,softness:.8},gestureA:"none",gestureB:"none",motion:"hold"};
 const state={activeSceneId:"s1",script:{sceneIds:["s1","s2"],characterIds:["maria","jon"],draftNumber:1},scenes:["s1","s2"].map(id=>({id,title:id,functionId:"setup",pacing:50,conflictLevel:50,emotionalWeight:50,characterIds:["maria","jon"]})),scene:{lines:[line]},clips:[{id:"c1",source:"take1",start:0,end:3}],sources:[{id:"take1",duration:3}],duration:3,timing:{status:"verified-clear",recordedDialogue:false,externalAudio:false,absoluteCues:false},mix:{master:.8,room:{level:.3,mute:false},pulse:{level:.4,mute:false},effect:{level:.2,mute:true},cue:0},plan:{projectId:"film-1",status:"draft"}};
 const catalog=ids=>ids.map(id=>({id}));
 function fixture({storage=true}={}){
  let data=copy(state),revision=3,ledger={project:"film-1",version:0,entries:[]},denied=new Set(),reads=0,writes=0,journalWrites=0,failCAS=false;
  const authorize=(actor,key,c)=>actor==="director"&&c.world==="film"&&c.project==="film-1"&&!denied.has(key);
  const read=()=>{reads++;return {state:copy(data),revision};},write=(c,expected,next)=>{if(expected!==revision)return false;data=copy(next);revision++;writes++;return true;};
  const journalStorage={readHistory:()=>copy(ledger),writeHistory:(c,expected,next,expectedProject)=>{if(failCAS||expected!==ledger.version||expectedProject!==revision)return false;ledger=copy(next);journalWrites++;return true;}};
  const director=createDirectorAssistant({directions:catalog(["neutral","guarded","curious","uneasy","resolved"]),gestures:catalog(["none"]),motions:catalog(["hold"]),blocking:catalog(["dialogue"]),copy});
  const camera=createCameraAssistant({modes:catalog(["locked"]),lenses:[24,28,35,50,70,85],copy});
  const script=createScriptAssistant({sceneFunctions:[{id:"setup",purpose:"Establish"}],clone:copy});
  const forbidden=()=>{throw Error("unrelated adapter invoked");},adapters={director,camera,script,mentor:{advise:forbidden}};
  for(const [kind,key] of Object.entries({lighting:"lighting-shots",sound:"sound-mix",editing:"editing-timeline",post:"post-decision"}))adapters[kind]={propose:forbidden,actions:{["film:"+key]:forbidden}};
  let workspace,language;
  function restart(){workspace=createFilmWorkspace({read,write,authorize,copy,teamFactory:createFilmTeam,adapters,...(storage?{journalStorage}:{})});language=createFilmLanguage({read,authorize,workspace,adapters,copy});}restart();
  return {request:(text,extra={})=>language.interpret({actor:"director",project:"film-1",revision,text,...extra}),apply:id=>workspace.apply({actor:"director",id}),undo:id=>workspace.undo({actor:"director",id}),restart,state:()=>copy(data),ledger:()=>copy(ledger),reads:()=>reads,writes:()=>writes,journalWrites:()=>journalWrites,deny:k=>denied.add(k),edit:fn=>{fn(data);revision++;},rejectCAS:()=>failCAS=true};
 }
 const has=(rows,code)=>rows.some(x=>x.code===code);
 test("four exact commands and prototype keys rejected",()=>{eq([baseline,compare,checkpoint,history].map(filmJournalCommand),["baseline","compare","checkpoint","history"]);eq(filmJournalCommand("constructor"),null);eq(filmJournalCommand("Ikke "+baseline),null);});
 test("unconfigured store explicit missing",()=>{const f=fixture({storage:false});eq(f.request(baseline).status,"missing");eq(f.writes(),0);eq(f.journalWrites(),0);});
 test("baseline stored separately and film unchanged",()=>{const f=fixture(),before=f.state(),r=f.request(baseline);eq(r.status,"recorded");eq(r.filmChanged,false);eq(f.state(),before);eq(f.writes(),0);eq(f.journalWrites(),1);ok(has(f.ledger().entries[0].plan.tasks,"invalid-camera"));});
 test("journal stores only categories not dialogue or full project",()=>{const f=fixture();f.request(baseline);ok(!JSON.stringify(f.ledger()).includes("Jeg vil bli her"));ok(f.ledger().entries[0].plan.tasks.every(t=>Object.keys(t).sort().join(",")==="area,code,kind,scope"));});
 test("duplicate baseline does not overwrite",()=>{const f=fixture();f.request(baseline);eq(f.request(baseline).status,"already-registered");eq(f.journalWrites(),1);});
 test("compare and checkpoint need baseline",()=>{const f=fixture();eq(f.request(compare).status,"missing");eq(f.request(checkpoint).status,"missing");});
 test("same revision checkpoint no change",()=>{const f=fixture();f.request(baseline);eq(f.request(checkpoint).status,"no-change");eq(f.journalWrites(),1);});
 test("read-only compare keeps original ledger",()=>{const f=fixture();f.request(baseline);const r=f.request(compare);ok(has(r.comparison.stillObserved,"invalid-camera"));eq(f.journalWrites(),1);eq(f.writes(),0);});
 test("real camera proposal apply recheck",()=>{const f=fixture();f.request(baseline);const p=f.request("Bruk 50 mm objektiv",{index:0,role:"A"});eq(p.status,"preview");f.apply(p.id);eq(f.state().scene.lines[0].cameraSetup.lens,50);const r=f.request(compare);ok(has(r.comparison.notObservedOnRecheck,"invalid-camera"));eq(f.writes(),1);eq(f.journalWrites(),1);});
 test("real camera undo returns observation",()=>{const f=fixture();f.request(baseline);const p=f.request("Bruk 50 mm objektiv",{index:0,role:"A"});f.apply(p.id);f.undo(p.id);ok(has(f.request(compare).comparison.stillObserved,"invalid-camera"));});
 test("checkpoint persists across workspace restart",()=>{const f=fixture();f.request(baseline);const p=f.request("Bruk 50 mm objektiv",{index:0,role:"A"});f.apply(p.id);f.request(checkpoint);f.restart();const r=f.request(history);eq(r.history.entries.map(e=>e.plan.revision),[3,4]);eq(r.history.version,2);eq(f.journalWrites(),2);});
 test("different active scene cannot be treated as improvement",()=>{const f=fixture();f.request(baseline);f.edit(s=>{s.activeSceneId="s2";s.scene.lines[0].cameraSetup.lens=50;});const r=f.request(compare).comparison;eq(r.sameScene,false);ok(has(r.requiresReview,"invalid-camera"));ok(!has(r.notObservedOnRecheck,"invalid-camera"));});
 test("missing active scene identity cannot support comparison",()=>{const f=fixture();f.request(baseline);f.edit(s=>{delete s.activeSceneId;s.scene.lines[0].cameraSetup.lens=50;});ok(has(f.request(compare).comparison.requiresReview,"invalid-camera"));});
 test("missing camera evidence not resolved",()=>{const f=fixture();f.request(baseline);f.edit(s=>{delete s.scene.lines[0].cameraSetup;});const r=f.request(compare).comparison;ok(has(r.requiresReview,"invalid-camera"));ok(!has(r.notObservedOnRecheck,"invalid-camera"));});
 test("new technical finding detected on same scene",()=>{const f=fixture();f.request(baseline);f.edit(s=>s.scene.lines[0].cameraSetup.exposure=3);ok(has(f.request(compare).comparison.newlyObserved,"invalid-light"));});
 test("history read permission checked before project read",()=>{const f=fixture();f.deny("film:revision-history:read");throws(()=>f.request(history),"forbidden");eq(f.reads(),0);});
 test("write permission checked before baseline",()=>{const f=fixture();f.deny("film:revision-history:write");throws(()=>f.request(baseline),"forbidden");eq(f.reads(),0);eq(f.journalWrites(),0);});
 test("read-only history and compare need no write permission",()=>{const f=fixture();f.request(baseline);f.deny("film:revision-history:write");eq(f.request(history).status,"history");eq(f.request(compare).status,"review");});
 test("specialist analysis permission required",()=>{const f=fixture();f.deny("film:analysis:sound");throws(()=>f.request(compare),"forbidden");eq(f.reads(),0);});
 test("failed storage CAS leaves journal and film unchanged",()=>{const f=fixture(),before=f.state();f.rejectCAS();throws(()=>f.request(baseline),"stale journal");eq(f.ledger().entries,[]);eq(f.state(),before);});
 test("stale project request rejected",()=>{const f=fixture();f.edit(s=>s.duration=4);throws(()=>f.request(baseline,{revision:3}),"stale context");eq(f.journalWrites(),0);});
 test("cross-project comparisons forbidden",()=>{const p={project:"a",revision:3,tasks:[]};throws(()=>compareFilmRevisionPlans(p,{...p,project:"b"}),"invalid comparison");});
 test("original revision plan command still routes",()=>{const f=fixture();eq(f.request("Lag en revisjonsplan for filmen").scope,"film-revision-plan");});
 return results;
}
for(const t of checks({filmJournalCommand,compareFilmRevisionPlans,createScriptAssistant,createCameraAssistant,createDirectorAssistant,createFilmTeam,createFilmWorkspace,createFilmLanguage})){assert.ok(t.pass,t.name+": "+t.error);console.log("PASS "+t.name);}

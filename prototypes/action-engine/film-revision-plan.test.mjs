import assert from "node:assert/strict";
import {filmRevisionCommand,buildFilmRevisionPlan,REVISION_AREAS} from "./film-revision-plan.mjs";
import {createScriptAssistant} from "./film-script.mjs";
import {createDirectorAssistant} from "./film-director.mjs";
import {createFilmTeam} from "./film-team.mjs";
import {createFilmWorkspace} from "./film-workspace.mjs";
import {createFilmLanguage} from "./film-language.mjs";
function checks({filmRevisionCommand,buildFilmRevisionPlan,REVISION_AREAS,createScriptAssistant,createDirectorAssistant,createFilmTeam,createFilmWorkspace,createFilmLanguage}){
 const copy=x=>x===undefined?undefined:JSON.parse(JSON.stringify(x)),eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error("mismatch "+JSON.stringify(a)+" != "+JSON.stringify(b));},ok=x=>{if(!x)throw Error("assertion failed");},throws=(fn,part)=>{try{fn();}catch(e){if(!String(e).includes(part))throw e;return;}throw Error("expected "+part);};
 const results=[],test=(name,fn)=>{try{fn();results.push({name,pass:true});}catch(e){results.push({name,pass:false,error:String(e)});}};
 const cmd="Lag en revisjonsplan for filmen";
 const line=(role,text,direction="inherit")=>({role,text,direction,duration:3,camera:"wide",cameraSetup:{lens:35,mode:"locked",distance:2,exposure:0,keyPower:.7,fillPower:.5,bounce:.2,softness:.8},gestureA:"none",gestureB:"none",motion:"hold"});
 const scene={lines:[line("A","Jeg vil bli her."),line("B","Jeg vil ikke bli her."),line("A","Jeg vet ikke.")]};
 const meta=(id,functionId,pacing)=>({id,title:id,functionId,pacing,conflictLevel:50,emotionalWeight:50,characterIds:["maria","jon"]});
 const state={script:{sceneIds:["s1","s2","s3"],characterIds:["maria","jon"],draftNumber:1},scenes:[meta("s1","setup",20),meta("s2","conflict",50),meta("s3","conflict",90)],filmContinuity:{projectId:"film-1",revision:3,draftNumber:1,scenes:["s1","s2","s3"].map(sceneId=>({sceneId,roleCharacterIds:{A:"maria",B:"jon"},scene:copy(scene)}))},narrativeThreads:{projectId:"film-1",revision:3,draftNumber:1,threads:[{id:"secret",status:"open",setupSceneIds:["s2"],payoffSceneIds:[]}]},scene,clips:[{id:"c1",source:"take1",start:0,end:3},{id:"c2",source:"take1",start:3,end:6},{id:"c3",source:"take1",start:6,end:9}],sources:[{id:"take1",duration:9}],duration:9,timing:{status:"verified-clear",recordedDialogue:false,externalAudio:false,absoluteCues:false},mix:{master:.8,room:{level:.3,mute:false},pulse:{level:.4,mute:false},effect:{level:.2,mute:true},cue:0},recordings:{A:{available:true}},plan:{projectId:"film-1",status:"draft"}};
 const script=createScriptAssistant({sceneFunctions:[{id:"setup",purpose:"Establish"},{id:"conflict",purpose:"Conflict"}],clone:copy});
 const plan=(s=state)=>buildFilmRevisionPlan({state:s,actor:"director",project:"film-1",revision:3,copy,scriptReview:script.review});
 function fixture(){
  let data=copy(state),revision=3,denied=new Set(),reads=0,writes=0;
  const authorize=(actor,key,c)=>actor==="director"&&c.world==="film"&&c.project==="film-1"&&!denied.has(key);
  const read=()=>{reads++;return {state:copy(data),revision};},write=(c,expected,next)=>{if(expected!==revision)return false;data=copy(next);revision++;writes++;return true;};
  const catalog=ids=>ids.map(id=>({id}));
  const director=createDirectorAssistant({directions:catalog(["neutral","guarded","curious","uneasy","resolved"]),gestures:catalog(["none","listen"]),motions:catalog(["hold","wave"]),blocking:catalog(["dialogue","distance"]),copy});
  const forbidden=()=>{throw Error("unrelated adapter invoked");},adapters={director,script,mentor:{advise:forbidden}};
  for(const [kind,key] of Object.entries({camera:"camera-shots",lighting:"lighting-shots",sound:"sound-mix",editing:"editing-timeline",post:"post-decision"}))adapters[kind]={propose:forbidden,actions:{["film:"+key]:forbidden}};
  const workspace=createFilmWorkspace({read,write,authorize,copy,teamFactory:createFilmTeam,adapters}),language=createFilmLanguage({read,authorize,workspace,adapters,copy});
  return {request:(text=cmd,extra={})=>language.interpret({actor:"director",project:"film-1",revision,text,...extra}),workspace,state:()=>copy(data),reads:()=>reads,writes:()=>writes,deny:k=>denied.add(k),edit:()=>{data.scene.lines[0].text+="!";revision++;}};
 }
 test("exact revision commands",()=>{ok(filmRevisionCommand(cmd));ok(filmRevisionCommand("Prioriter forbedringene i filmen."));ok(!filmRevisionCommand("Ikke "+cmd));ok(!filmRevisionCommand(cmd+"; endre alt"));});
 test("seven specialist coverage",()=>{const p=plan();eq(REVISION_AREAS.length,7);ok(REVISION_AREAS.every(a=>p.coverage[a]==="reviewed"));});
 test("film structure and scene scopes explicit",()=>{const p=plan();eq(p.coverage.structure,"review");ok(p.tasks.some(t=>t.scope==="film-structure"));ok(p.tasks.some(t=>t.scope==="current-scene"));});
 test("creative alternatives carry choices and tradeoffs",()=>{const t=plan().tasks.find(t=>t.code==="repeated-registered-function");eq(t.options.length,3);ok(t.options.every(o=>o.tradeoff&&o.requiresReview));});
 test("open thread offers resolution and deliberate openness",()=>eq(plan().tasks.find(t=>t.code==="registered-open-thread").options.map(o=>o.id),["resolve","leave-open"]));
 test("camera repetition identified without quality verdict",()=>{const t=plan().tasks.find(t=>t.code==="repeated-framing");eq(t.kind,"creative");eq(t.scope,"current-scene");});
 test("sound instruction is optional and not executed",()=>{const t=plan().tasks.find(t=>t.code==="dialogue-balance");eq(t.suggestedInstruction,"gi dialogen mer plass");eq(t.execution,"none");ok(t.requiresHumanReview);});
 test("editing rhythm evidence retained",()=>{const t=plan().tasks.find(t=>t.code==="equal-length");eq(t.evidence,{count:3,seconds:3});});
 test("technical and missing data first",()=>{const s=copy(state);s.scene.lines[0].cameraSetup.lens=999;delete s.timing;const p=plan(s);eq(p.phases[0].id,"foundation");ok(p.tasks[0].kind==="technical");ok(p.tasks.some(t=>t.code==="timing-review"&&t.phase==="foundation"));});
 test("source overrun technical not creative",()=>{const s=copy(state);s.sources[0].duration=7;const t=plan(s).tasks.find(t=>t.code==="source-overrun");eq(t.phase,"foundation");eq(t.kind,"technical");});
 test("missing data does not become zero or successful coverage",()=>{const s=copy(state);delete s.mix;const p=plan(s);eq(p.coverage.sound,"missing");ok(p.tasks.some(t=>t.area==="sound"&&t.code==="coverage-missing"));});
 test("missing whole film structure still yields scene review",()=>{const s=copy(state);delete s.script;delete s.scenes;const p=plan(s);eq(p.coverage.structure,"missing");ok(p.tasks.some(t=>t.code==="structure-unavailable"));ok(p.tasks.some(t=>t.code==="repeated-framing"));});
 test("missing thread data explicit",()=>{const s=copy(state);delete s.narrativeThreads;ok(plan(s).tasks.some(t=>t.code==="thread-coverage"));});
 test("partial character continuity explicit",()=>{const s=copy(state);s.filmContinuity.scenes.pop();ok(plan(s).tasks.some(t=>t.code==="continuity-coverage"));});
 test("stale narrative data not treated as valid",()=>{const s=copy(state);s.narrativeThreads.revision=2;eq(plan(s).coverage.structure,"clarify");});
 test("phase gates refer only to earlier populated phases",()=>{const s=copy(state);delete s.timing;const p=plan(s),ids=p.phases.map(x=>x.id);for(const [i,x] of p.phases.entries())eq(x.reviewAfter,ids.slice(0,i));});
 test("every task appears once in phase list",()=>{const p=plan(),ids=p.phases.flatMap(x=>x.taskIds);eq(new Set(ids).size,p.tasks.length);eq(ids.slice().sort(),p.tasks.map(t=>t.id).sort());});
 test("no execution or release readiness claim",()=>{const p=plan();ok(p.tasks.every(t=>t.requiresHumanReview&&t.execution==="none"));eq(p.releaseReadiness,"not-assessed");eq(p.readOnly,true);});
 test("determinism and no mutation",()=>{const before=copy(state);eq(plan(),plan());eq(state,before);});
 test("missing script review adapter marked incomplete",()=>{const p=buildFilmRevisionPlan({state,actor:"director",project:"film-1",revision:3,copy,scriptReview:()=>{throw Error("unavailable");}});eq(p.coverage.script,"incomplete");ok(p.tasks.some(t=>t.code==="coverage-incomplete"));});
 test("authorized language one snapshot no writes",()=>{const f=fixture(),before=f.state(),p=f.request();eq(p.scope,"film-revision-plan");eq(p.readOnly,true);eq(f.reads(),1);eq(f.writes(),0);eq(f.state(),before);});
 test("every specialist read permission required before reading",()=>{for(const area of REVISION_AREAS){const f=fixture();f.deny("film:analysis:"+area);throws(()=>f.request(),"forbidden");eq(f.reads(),0);}});
 test("direct workspace call also enforces all read permissions",()=>{const f=fixture();f.deny("film:analysis:sound");throws(()=>f.workspace.propose({actor:"director",project:"film-1",revision:3,specialist:"film-revision-plan",text:cmd}),"forbidden");eq(f.reads(),0);});
 test("no write permission required",()=>{const f=fixture();f.deny("film:director-cue");f.deny("film:script-scene");eq(f.request().status,"review");eq(f.writes(),0);});
 test("stale request denied",()=>{const f=fixture();f.edit();throws(()=>f.request(cmd,{revision:3}),"stale context");eq(f.writes(),0);});
 test("previous film alternative routing works",()=>{const f=fixture();eq(f.request("Foreslå alternative fortellerløsninger").scope,"film-creative-alternatives");});
 test("previous single director proposal works",()=>{const f=fixture(),p=f.request("Spill mer urolig",{index:0,role:"A"});eq(p.status,"preview");eq(p.changes[0].after,"uneasy");});
 return results;
}
for(const t of checks({filmRevisionCommand,buildFilmRevisionPlan,REVISION_AREAS,createScriptAssistant,createDirectorAssistant,createFilmTeam,createFilmWorkspace,createFilmLanguage})){assert.ok(t.pass,t.name+": "+t.error);console.log("PASS "+t.name);}

import assert from "node:assert/strict";
import {characterContinuityCommand,reviewCharacterContinuity} from "./film-character-continuity.mjs";
import {createDirectorAssistant} from "./film-director.mjs";
import {createFilmTeam} from "./film-team.mjs";
import {createFilmWorkspace} from "./film-workspace.mjs";
import {createFilmLanguage} from "./film-language.mjs";
function checks({characterContinuityCommand,reviewCharacterContinuity,createDirectorAssistant,createFilmTeam,createFilmWorkspace,createFilmLanguage}){
 const copy=x=>x===undefined?undefined:JSON.parse(JSON.stringify(x)),eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error("mismatch "+JSON.stringify(a)+" != "+JSON.stringify(b));},ok=x=>{if(!x)throw Error("assertion failed");},throws=(fn,part)=>{try{fn();}catch(e){if(!String(e).includes(part))throw e;return;}throw Error("expected "+part);};
 const results=[],test=(name,fn)=>{try{fn();results.push({name,pass:true});}catch(e){results.push({name,pass:false,error:String(e)});}};
 const cmd="Analyser karakterkontinuiteten i filmen";
 const line=(role,text,direction="inherit")=>({role,text,direction,duration:3,camera:role,cameraSetup:{lens:50},gestureA:"none",gestureB:"none",motion:"hold"});
 const snap=(sceneId,A,B,lines)=>({sceneId,roleCharacterIds:{A,B},scene:{A:{cast:"actor-01",direction:"neutral"},B:{cast:"actor-02",direction:"neutral"},lines}});
 const first=snap("s1","maria","jon",[line("A","Jeg vil bli her.","guarded"),line("B","Jeg vil ikke bli her.")]);
 const second=snap("s2","jon","maria",[line("B","Jeg vil ikke bli her.","uneasy"),line("A","Jeg vil ikke bli her.")]);
 const third=snap("s3","maria","eva",[line("A","Jeg vil dra."),line("B","Jeg vil ikke dra.")]);
 const state={script:{sceneIds:["s1","s2","s3"],characterIds:["maria","jon","eva"],draftNumber:2},filmContinuity:{projectId:"film-1",revision:3,draftNumber:2,scenes:[third,first,second]},scene:copy(second.scene),takes:[{id:"old"}],mix:{master:.65}};
 const review=(s=state,project="film-1",revision=3)=>reviewCharacterContinuity({state:s,project,revision});
 function fixture(){
  let data=copy(state),revision=3,denied=new Set(),reads=0,writes=0;
  const authorize=(actor,key,c)=>actor==="director"&&c.world==="film"&&c.project==="film-1"&&!denied.has(key);
  const read=()=>{reads++;return {state:copy(data),revision};},write=(c,expected,next)=>{if(expected!==revision)return false;data=copy(next);revision++;writes++;return true;};
  const catalog=ids=>ids.map(id=>({id}));
  const director=createDirectorAssistant({directions:catalog(["neutral","guarded","curious","uneasy","resolved"]),gestures:catalog(["none","listen"]),motions:catalog(["hold","wave"]),blocking:catalog(["dialogue","distance"]),copy});
  const forbidden=()=>{throw Error("unrelated adapter invoked");},adapters={director,mentor:{advise:forbidden}};
  for(const [kind,key] of Object.entries({camera:"camera-shots",lighting:"lighting-shots",sound:"sound-mix",script:"script-scene",editing:"editing-timeline",post:"post-decision"}))adapters[kind]={propose:forbidden,actions:{["film:"+key]:forbidden}};
  const workspace=createFilmWorkspace({read,write,authorize,copy,teamFactory:createFilmTeam,adapters}),language=createFilmLanguage({read,authorize,workspace,adapters,copy});
  return {request:(text=cmd,extra={})=>language.interpret({actor:"director",project:"film-1",revision,text,...extra}),workspace,state:()=>copy(data),reads:()=>reads,writes:()=>writes,deny:k=>denied.add(k),edit:()=>{data.scene.lines[0].text+="!";revision++;}};
 }
 test("two exact commands and no negated or compound request",()=>{ok(characterContinuityCommand(cmd));ok(characterContinuityCommand("Analyser karakterutviklingen gjennom filmen."));ok(!characterContinuityCommand("Ikke "+cmd));ok(!characterContinuityCommand(cmd+"; endre manuset"));});
 test("script order rather than snapshot order",()=>eq(review().coverage.map(c=>c.sceneId),["s1","s2","s3"]));
 test("three scenes and three stable characters",()=>eq(review().summary,{scenes:3,reviewed:3,missing:0,characters:3}));
 test("same character survives role switch",()=>{const p=review().characters.find(c=>c.characterId==="maria");eq(p.appearances.map(a=>[a.sceneId,a.role]),[["s1","A"],["s2","B"],["s3","A"]]);});
 test("same actor model not treated as same character",()=>{const p=review().characters.find(c=>c.characterId==="jon");eq(p.appearances.map(a=>a.sceneId),["s1","s2"]);});
 test("cross-scene reversal linked to exact dialogue evidence",()=>{const f=review().findings.filter(x=>x.kind==="changed-declaration-between-scenes");eq(f.length,1);eq(f[0].characterId,"maria");eq(f[0].certainty,"possible");eq(f[0].evidence.map(e=>[e.sceneId,e.role,e.quote]),[["s1","A","Jeg vil bli her."],["s2","B","Jeg vil ikke bli her."]]);});
 test("authored direction observation distinct from emotion",()=>{const f=review().findings.filter(x=>x.kind==="changed-authored-direction");ok(f.length>0);ok(f.every(x=>x.certainty==="observation"));});
 test("relationships only grounded in observed exchanges",()=>{const r=review().relationships;eq(r.map(x=>[x.sceneId,x.characterIds]),[["s1",["maria","jon"]],["s3",["maria","eva"]]]);ok(r.every(x=>x.certainty==="possible"));});
 test("missing snapshot yields explicit partial coverage",()=>{const s=copy(state);s.filmContinuity.scenes=s.filmContinuity.scenes.filter(x=>x.sceneId!=="s2");eq(review(s).summary,{scenes:3,reviewed:2,missing:1,characters:3});eq(review(s).coverage[1].status,"missing");});
 test("history gap prevents cross-scene conclusions",()=>{const s=copy(state);s.filmContinuity.scenes=s.filmContinuity.scenes.filter(x=>x.sceneId!=="s2");s.filmContinuity.scenes.find(x=>x.sceneId==="s3").scene.lines[0].text="Jeg vil ikke bli her.";eq(review(s).findings,[]);});
 test("unknown role mapping abstains",()=>{const s=copy(state);s.filmContinuity.scenes.find(x=>x.sceneId==="s2").roleCharacterIds.B="unknown";eq(review(s).coverage[1].status,"missing");});
 test("same character mapped to both roles abstains",()=>{const s=copy(state);s.filmContinuity.scenes.find(x=>x.sceneId==="s2").roleCharacterIds.B="jon";eq(review(s).coverage[1].status,"missing");});
 test("missing film data does not invent history",()=>eq(review({scene:state.scene}).status,"missing"));
 test("wrong project and revision rejected",()=>{eq(review(state,"film-2").status,"clarify");eq(review(state,"film-1",4).status,"clarify");});
 test("wrong draft rejected",()=>{const s=copy(state);s.script.draftNumber++;eq(review(s).status,"clarify");});
 test("duplicate snapshot rejected",()=>{const s=copy(state);s.filmContinuity.scenes[0]=s.filmContinuity.scenes[1];eq(review(s).status,"clarify");});
 test("duplicate script scene id rejected",()=>{const s=copy(state);s.script.sceneIds[1]="s1";eq(review(s).status,"clarify");});
 test("invalid scene evidence marked missing",()=>{const s=copy(state);s.filmContinuity.scenes.find(x=>x.sceneId==="s2").scene.lines[0].duration=1;eq(review(s).coverage[1].status,"missing");});
 test("deterministic nonmutating analysis",()=>{const before=copy(state);eq(review(),review());eq(state,before);});
 test("authorized language routes film-wide read-only review",()=>{const f=fixture(),before=f.state(),r=f.request();eq(r.scope,"film-character-continuity");eq(r.readOnly,true);eq(r.summary.reviewed,3);eq(f.state(),before);eq(f.writes(),0);});
 test("director analysis authorization before read",()=>{const f=fixture();f.deny("film:analysis:director");throws(()=>f.request(),"forbidden");eq(f.reads(),0);});
 test("script analysis authorization before read",()=>{const f=fixture();f.deny("film:analysis:script");throws(()=>f.request(),"forbidden");eq(f.reads(),0);});
 test("director write permission unnecessary",()=>{const f=fixture();f.deny("film:director-cue");eq(f.request().status,"review");eq(f.writes(),0);});
 test("stale request rejected before analysis",()=>{const f=fixture();f.edit();throws(()=>f.request(cmd,{revision:3}),"stale context");});
 test("new revision requires refreshed continuity snapshot",()=>{const f=fixture();f.edit();eq(f.request().status,"clarify");});
 test("earlier single-scene character review remains compatible",()=>{const f=fixture();eq(f.request("Analyser karaktermål og undertekst").scope,"current-scene-character-review");});
 test("ordinary director proposal remains compatible",()=>{const f=fixture(),p=f.request("Spill mer urolig",{index:0,role:"B"});eq(p.status,"no-change");});
 return results;
}
for(const t of checks({characterContinuityCommand,reviewCharacterContinuity,createDirectorAssistant,createFilmTeam,createFilmWorkspace,createFilmLanguage})){assert.ok(t.pass,t.name+": "+t.error);console.log("PASS "+t.name);}

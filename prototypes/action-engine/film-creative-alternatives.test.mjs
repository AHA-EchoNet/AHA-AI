import assert from "node:assert/strict";
import {filmAlternativesCommand,reviewFilmAlternatives} from "./film-creative-alternatives.mjs";
import {createDirectorAssistant} from "./film-director.mjs";
import {createFilmTeam} from "./film-team.mjs";
import {createFilmWorkspace} from "./film-workspace.mjs";
import {createFilmLanguage} from "./film-language.mjs";
function checks({filmAlternativesCommand,reviewFilmAlternatives,createDirectorAssistant,createFilmTeam,createFilmWorkspace,createFilmLanguage}){
 const copy=x=>x===undefined?undefined:JSON.parse(JSON.stringify(x)),eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error("mismatch "+JSON.stringify(a)+" != "+JSON.stringify(b));},ok=x=>{if(!x)throw Error("assertion failed");},throws=(fn,part)=>{try{fn();}catch(e){if(!String(e).includes(part))throw e;return;}throw Error("expected "+part);};
 const results=[],test=(name,fn)=>{try{fn();results.push({name,pass:true});}catch(e){results.push({name,pass:false,error:String(e)});}};
 const cmd="Foreslå alternative fortellerløsninger",move="Vurder alternative plasseringer av scenen";
 const ids=["s1","s2","s3","s4"],scene=(id,functionId,pacing,characterIds)=>({id,title:id,functionId,pacing,conflictLevel:50,emotionalWeight:50,characterIds});
 const line=(role,text)=>({role,text,direction:"inherit",duration:3,camera:role,cameraSetup:{lens:50},gestureA:"none",gestureB:"none",motion:"hold"});
 const snapshot=(sceneId,lines)=>({sceneId,roleCharacterIds:{A:"maria",B:"jon"},scene:{A:{direction:"neutral"},B:{direction:"neutral"},lines}});
 const state={script:{sceneIds:ids,characterIds:["maria","jon","eva"],draftNumber:2},scenes:[scene("s4","resolution",30,["maria","eva"]),scene("s2","conflict",50,["maria","jon"]),scene("s1","setup",20,["maria","jon"]),scene("s3","conflict",90,["maria","eva"])],filmContinuity:{projectId:"film-1",revision:3,draftNumber:2,scenes:[snapshot("s1",[line("A","Jeg vil bli her."),line("B","Hei.")]),snapshot("s2",[line("A","Jeg vil ikke bli her."),line("B","Hei.")])]},narrativeThreads:{projectId:"film-1",revision:3,draftNumber:2,threads:[{id:"key",status:"resolved",setupSceneIds:["s1"],payoffSceneIds:["s2"]},{id:"secret",status:"open",setupSceneIds:["s2"],payoffSceneIds:[]},{id:"ambiguity",status:"intentionally-open",setupSceneIds:["s3"],payoffSceneIds:[]}]},scene:{lines:[line("A","Jeg vil bli her.")]},takes:[{id:"old"}],mix:{master:.65}};
 const review=(text=cmd,sceneId,s=state)=>reviewFilmAlternatives({state:s,project:"film-1",revision:3,text,sceneId});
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
 test("exact command matching",()=>{eq(filmAlternativesCommand(cmd),"alternatives");eq(filmAlternativesCommand(move+"."),"placement");eq(filmAlternativesCommand("Ikke "+cmd),null);eq(filmAlternativesCommand(cmd+"; endre manuset"),null);});
 test("multiple creative alternatives with tradeoffs",()=>{const t=review().topics.find(t=>t.kind==="repeated-registered-function");eq(t.options.map(o=>o.id),["behold","differentiate","combine"]);ok(t.options.every(o=>o.tradeoff&&o.check&&o.requiresReview));});
 test("specific evidence and affected entities",()=>{const t=review().topics.find(t=>t.kind==="repeated-registered-function");eq(t.evidence.map(e=>e.sceneId),["s2","s3"]);eq(t.affected.threadIds,["key","secret","ambiguity"]);eq(t.affected.characterIds,["maria","jon","eva"]);});
 test("open thread can remain open",()=>{const t=review().topics.find(t=>t.kind==="registered-open-thread");eq(t.options.map(o=>o.id),["resolve","leave-open"]);});
 test("intentional ambiguity not problematized",()=>ok(!review().topics.some(t=>t.kind==="registered-open-thread"&&t.affected.sceneIds.includes("s3"))));
 test("character reversal alternatives linked to literal evidence",()=>{const t=review().topics.find(t=>t.kind==="changed-declaration-between-scenes");eq(t.evidence.map(e=>e.quote),["Jeg vil bli her.","Jeg vil ikke bli her."]);eq(t.options.map(o=>o.id),["preserve-change","clarify-transition"]);});
 test("scene filter retains only relevant evidence",()=>{const r=review(cmd,"s4");ok(r.topics.length>0);ok(r.topics.every(t=>t.evidence.some(e=>e.sceneId==="s4")));});
 test("invalid selected scene rejected",()=>{eq(review(cmd,"unknown").status,"clarify");eq(review(move,"unknown").status,"clarify");});
 test("placement returns baseline and both neighboring alternatives",()=>eq(review(move,"s2").options.map(o=>o.id),["keep","earlier","later"]));
 test("baseline has zero structural changes",()=>{const o=review(move,"s2").options[0];eq(o.order,ids);eq(o.effects.movedSceneIds,[]);eq(o.effects.removedAdjacentPairs,[]);eq(o.effects.threadEffects,[]);eq(o.effects.characterEffects,[]);});
 test("earlier move changes order but preserves all scene IDs",()=>{const o=review(move,"s2").options[1];eq(o.order,["s2","s1","s3","s4"]);eq(o.effects.movedSceneIds,["s1","s2"]);});
 test("reversed setup/payoff dependency detected",()=>{const o=review(move,"s2").options[1];eq(o.effects.threadEffects,[{threadId:"key",before:"setup-not-after-payoff",after:"payoff-before-setup",sceneIds:["s1","s2"]}]);});
 test("later move with unchanged setup/payoff relation",()=>{const o=review(move,"s2").options[2];eq(o.order,["s1","s3","s2","s4"]);eq(o.effects.threadEffects,[]);});
 test("exact adjacency differences",()=>{const e=review(move,"s2").options[1].effects;eq(e.removedAdjacentPairs,[["s1","s2"],["s2","s3"]]);eq(e.addedAdjacentPairs,[["s2","s1"],["s1","s3"]]);});
 test("character appearance order impact",()=>{const e=review(move,"s2").options[1].effects;eq(e.characterEffects.map(c=>c.characterId),["maria","jon"]);eq(e.characterEffects[1].after,["s2","s1"]);});
 test("first and last scene boundaries",()=>{eq(review(move,"s1").options.map(o=>o.id),["keep","later"]);eq(review(move,"s4").options.map(o=>o.id),["keep","earlier"]);});
 test("single scene keeps one placement",()=>{const s=copy(state);s.script.sceneIds=["s1"];s.scenes=s.scenes.filter(x=>x.id==="s1");delete s.narrativeThreads;delete s.filmContinuity;eq(review(move,"s1",s).options.map(o=>o.id),["keep"]);});
 test("missing scene prevents placement comparison",()=>{const s=copy(state);s.scenes=s.scenes.filter(x=>x.id!=="s3");eq(review(move,"s2",s).status,"missing");});
 test("missing threads do not fabricate dependencies",()=>{const s=copy(state);delete s.narrativeThreads;const o=review(move,"s2",s).options[1];eq(o.effects.threadEffects,[]);eq(o.effects.affected.coverage.threads,"missing");});
 test("stale thread metadata rejected",()=>{const s=copy(state);s.narrativeThreads.revision=2;eq(review(cmd,undefined,s).status,"clarify");});
 test("deterministic and immutable alternatives and placements",()=>{const before=copy(state);eq(review(),review());eq(review(move,"s2"),review(move,"s2"));eq(state,before);});
 test("authorized language review does not write",()=>{const f=fixture(),before=f.state(),r=f.request();eq(r.scope,"film-creative-alternatives");eq(r.readOnly,true);eq(f.state(),before);eq(f.writes(),0);});
 test("selected scene propagated through language router",()=>{const f=fixture(),r=f.request(move,{sceneId:"s2"});eq(r.sceneId,"s2");eq(r.options.length,3);eq(f.writes(),0);});
 test("script read authorization before state retrieval",()=>{const f=fixture();f.deny("film:analysis:script");throws(()=>f.request(),"forbidden");eq(f.reads(),0);});
 test("director history authorization before state retrieval",()=>{const f=fixture();f.deny("film:analysis:director");throws(()=>f.request(),"forbidden");eq(f.reads(),0);});
 test("no write permission required",()=>{const f=fixture();f.deny("film:director-cue");eq(f.request().status,"review");eq(f.writes(),0);});
 test("stale request denied",()=>{const f=fixture();f.edit();throws(()=>f.request(cmd,{revision:3}),"stale context");eq(f.writes(),0);});
 test("earlier structure command preserved",()=>{const f=fixture();eq(f.request("Analyser filmens dramaturgi").scope,"film-structure-review");});
 test("ordinary director proposal preserved",()=>{const f=fixture(),p=f.request("Spill mer urolig",{index:0,role:"A"});eq(p.status,"preview");eq(p.changes[0].after,"uneasy");eq(f.writes(),0);});
 return results;
}
for(const t of checks({filmAlternativesCommand,reviewFilmAlternatives,createDirectorAssistant,createFilmTeam,createFilmWorkspace,createFilmLanguage})){assert.ok(t.pass,t.name+": "+t.error);console.log("PASS "+t.name);}

import assert from "node:assert/strict";
import {characterDynamicsCommand,reviewCharacterDynamics} from "./film-character-dynamics.mjs";
import {createDirectorAssistant} from "./film-director.mjs";
import {createFilmTeam} from "./film-team.mjs";
import {createFilmWorkspace} from "./film-workspace.mjs";
import {createFilmLanguage} from "./film-language.mjs";
function checks({characterDynamicsCommand,reviewCharacterDynamics,createDirectorAssistant,createFilmTeam,createFilmWorkspace,createFilmLanguage}){
 const copy=x=>x===undefined?undefined:JSON.parse(JSON.stringify(x)),eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error("mismatch "+JSON.stringify(a)+" != "+JSON.stringify(b));},ok=x=>{if(!x)throw Error("assertion failed");},throws=(fn,part)=>{try{fn();}catch(e){if(!String(e).includes(part))throw e;return;}throw Error("expected "+part);};
 const results=[],test=(name,fn)=>{try{fn();results.push({name,pass:true});}catch(e){results.push({name,pass:false,error:String(e)});}};
 const cmd="Analyser karaktermål og undertekst";
 const line=(role,text,direction="inherit")=>({role,text,direction,duration:3,camera:role,cameraSetup:{lens:50},gestureA:"none",gestureB:"none",motion:"hold"});
 const scene={title:"Avreisen",A:{direction:"guarded"},B:{direction:"curious"},lines:[line("A","Jeg vil bli her."),line("B","Jeg vil ikke bli her."),line("A","Hva har skjedd?"),line("B","Jeg vil ikke fortelle det.","neutral"),line("A","Jeg vil ikke bli her."),line("B","Jeg ønsker å dra."),line("A","Kanskje jeg vil bli her."),line("B","")],blocking:"dialogue"};
 const review=(s=scene)=>reviewCharacterDynamics(s);
 const one=(text)=>review({lines:[line("A",text)]}).roles.A.declarations;
 function fixture(){
  let state={scene:copy(scene),takes:[{id:"old"}],mix:{master:.65}},revision=3,denied=new Set(),reads=0,writes=0;
  const authorize=(actor,key,c)=>actor==="director"&&c.world==="film"&&c.project==="film-1"&&!denied.has(key);
  const read=()=>{reads++;return {state:copy(state),revision};},write=(c,expected,next)=>{if(expected!==revision)return false;state=copy(next);revision++;writes++;return true;};
  const catalog=ids=>ids.map(id=>({id}));
  const director=createDirectorAssistant({directions:catalog(["neutral","guarded","curious","uneasy","resolved"]),gestures:catalog(["none","listen"]),motions:catalog(["hold","wave"]),blocking:catalog(["dialogue","distance"]),copy});
  const forbidden=()=>{throw Error("unrelated adapter invoked");},adapters={director,mentor:{advise:forbidden}};
  for(const [kind,key] of Object.entries({camera:"camera-shots",lighting:"lighting-shots",sound:"sound-mix",script:"script-scene",editing:"editing-timeline",post:"post-decision"}))adapters[kind]={propose:forbidden,actions:{["film:"+key]:forbidden}};
  const workspace=createFilmWorkspace({read,write,authorize,copy,teamFactory:createFilmTeam,adapters}),language=createFilmLanguage({read,authorize,workspace,adapters,copy});
  return {request:(text=cmd,extra={})=>language.interpret({actor:"director",project:"film-1",revision,text,...extra}),workspace,state:()=>copy(state),reads:()=>reads,writes:()=>writes,deny:k=>denied.add(k),edit:()=>{state.scene.lines[0].text+="!";revision++;}};
 }
 test("two exact commands and no compound instructions",()=>{ok(characterDynamicsCommand(cmd));ok(characterDynamicsCommand("Analyser karakterenes mål og relasjoner"));ok(!characterDynamicsCommand("Ikke "+cmd));ok(!characterDynamicsCommand(cmd+"; endre dialogen"));});
 test("declared wishes separated by role",()=>{const r=review();eq(r.roles.A.declarations.map(x=>[x.target,x.polarity]),[["bli her","for"],["bli her","against"]]);eq(r.roles.B.declarations.map(x=>[x.target,x.polarity]),[["bli her","against"],["fortelle det","against"],["dra","for"]]);});
 test("opposed adjacent declarations grounded in literal evidence",()=>{const t=review().tensions;eq(t.length,1);eq(t[0].target,"bli her");eq(t[0].certainty,"possible");eq(t[0].evidence.map(x=>x.quote),["Jeg vil bli her.","Jeg vil ikke bli her."]);});
 test("within-role reversal identified without attributing motive",()=>{const r=review().changes;eq(r.length,1);eq(r[0].role,"A");eq(r[0].certainty,"possible");eq(r[0].evidence.map(x=>x.index),[0,4]);});
 test("question followed by refusal has alternative readings",()=>{const r=review().exchanges;eq(r.length,1);eq(r[0].alternatives.map(x=>x.direction),["guarded","uneasy"]);eq(r[0].evidence.map(x=>x.index),[2,3]);});
 test("director baseline and authored cue kept separate",()=>{const r=review();eq(r.roles.A.authored,{baseline:"guarded",shots:[]});eq(r.roles.B.authored,{baseline:"curious",shots:[{index:3,direction:"neutral",source:"director-assigned"}]});});
 test("literal source text preserved",()=>{const r=review();for(const d of [...r.roles.A.declarations,...r.roles.B.declarations]){eq(d.evidence.quote,scene.lines[d.index].text);eq(d.source,"literal-declaration");}});
 test("unknown inner goals, relationship history and subtext remain unknown",()=>{for(const role of ["A","B"])eq(review().roles[role].unknowns,["Indre mål og motivasjon","Følelsesmessig undertekst","Relasjonshistorie"]);});
 test("conditional and uncertain statements abstain",()=>{for(const t of ["Jeg vil bli her hvis du blir.","Kanskje jeg vil dra.","Jeg vil dra, men ikke nå."])eq(one(t),[]);});
 test("quotation and question abstain",()=>{for(const t of ['«Jeg vil dra».','Jeg vil dra?','Jeg vil si at han sa at vi må dra.'])eq(one(t),[]);});
 test("complex or double negation abstains",()=>{for(const t of ["Jeg vil aldri dra.","Jeg vil ikke la ham ikke dra.","Jeg vil ikke dra uten deg."])eq(one(t),[]);});
 test("explicit refusal and desire polarity",()=>{eq(one("Jeg nekter å dra.")[0].polarity,"against");eq(one("Jeg ønsker å dra.")[0].polarity,"for");});
 test("nonadjacent cross-role claims not asserted as exchange",()=>{const s={lines:[line("A","Jeg vil dra."),line("A","Det er sent."),line("B","Jeg vil ikke dra.")]};eq(review(s).tensions,[]);});
 test("different targets do not imply opposition",()=>eq(review({lines:[line("A","Jeg vil dra."),line("B","Jeg vil ikke spise.")]}).tensions,[]));
 test("same polarity not opposition",()=>eq(review({lines:[line("A","Jeg vil dra."),line("B","Jeg vil dra.")]}).tensions,[]));
 test("silent and ordinary lines no fabricated goals",()=>{const r=review({lines:[line("A",""),line("B","Klokken er seks.")]});eq(r.roles.A.declarations,[]);eq(r.roles.B.declarations,[]);eq(r.tensions,[]);});
 test("malformed input rejected",()=>{eq(review({lines:[null]}).status,"clarify");eq(review({lines:[line("A","x".repeat(241))]}).status,"clarify");});
 test("deterministic nonmutating analysis",()=>{const before=copy(scene);eq(review(),review());eq(scene,before);});
 test("language routes authorized read-only analysis",()=>{const f=fixture(),before=f.state(),r=f.request();eq(r.scope,"current-scene-character-review");eq(r.readOnly,true);eq(r.project,"film-1");eq(f.state(),before);eq(f.writes(),0);});
 test("read authorization before data retrieval",()=>{const f=fixture();f.deny("film:analysis:script");throws(()=>f.request(),"forbidden");eq(f.reads(),0);});
 test("director permission not required for analysis",()=>{const f=fixture();f.deny("film:director-cue");eq(f.request().status,"review");eq(f.writes(),0);});
 test("stale revision rejected",()=>{const f=fixture();f.edit();throws(()=>f.request(cmd,{revision:3}),"stale context");eq(f.writes(),0);});
 test("old dialogue analysis routing remains functional",()=>{const f=fixture();eq(f.request("Analyser dramaturgien i scenen").scope,"current-scene");});
 test("regular director proposal unchanged",()=>{const f=fixture(),p=f.request("Spill mer urolig",{index:0,role:"A"});eq(p.status,"preview");eq(p.changes[0].after,"uneasy");eq(f.writes(),0);});
 return results;
}
for(const t of checks({characterDynamicsCommand,reviewCharacterDynamics,createDirectorAssistant,createFilmTeam,createFilmWorkspace,createFilmLanguage})){assert.ok(t.pass,t.name+": "+t.error);console.log("PASS "+t.name);}

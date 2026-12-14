import assert from "node:assert/strict";
import {dialogueDramaturgyCommand,reviewDialogueDramaturgy,planDialogueDirection} from "./film-dialogue-dramaturgy.mjs";
import {createDirectorAssistant} from "./film-director.mjs";
import {createFilmTeam} from "./film-team.mjs";
import {createFilmWorkspace} from "./film-workspace.mjs";
import {createFilmLanguage} from "./film-language.mjs";
function checks({dialogueDramaturgyCommand,reviewDialogueDramaturgy,planDialogueDirection,createDirectorAssistant,createFilmTeam,createFilmWorkspace,createFilmLanguage}){
 const copy=x=>x===undefined?undefined:JSON.parse(JSON.stringify(x)),eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error("mismatch "+JSON.stringify(a)+" != "+JSON.stringify(b));},ok=x=>{if(!x)throw Error("assertion failed");},throws=(fn,part)=>{try{fn();}catch(e){if(!String(e).includes(part))throw e;return;}throw Error("expected "+part);};
 const results=[],test=(name,fn)=>{try{fn();results.push({name,pass:true});}catch(e){results.push({name,pass:false,error:String(e)});}};
 const reviewCmd="Analyser dramaturgien i scenen",proposalCmd="Foreslå regi ut fra replikkene";
 const line=(text,role="A",direction="inherit",duration=3)=>({role,text,direction,duration,camera:role,cameraSetup:{lens:50},gestureA:"none",gestureB:"none",motion:"hold"});
 const scene={title:"Nøkkelen",lines:[line("Hvor var du?"),line("Jeg vil ikke fortelle det.","B"),line("Jeg vet ikke hva jeg skal gjøre."),line("Jeg må fortelle deg noe.","B"),line("Jeg har bestemt meg.","A","curious"),line("Jeg velger å gå.","B"),line("Hvis jeg nekter, hva skjer?"),line("","B")],blocking:"dialogue"};
 const review=(s=scene)=>reviewDialogueDramaturgy(s),kind=text=>review({lines:[line(text)]}).beats[0].kind;
 function fixture(input=scene){
  let state={scene:copy(input),takes:[{id:"old"}],mix:{master:.65}},revision=3,denied=new Set(),reads=0,writes=0;
  const authorize=(actor,key,c)=>actor==="director"&&c.world==="film"&&c.project==="film-1"&&!denied.has(key);
  const read=()=>{reads++;return {state:copy(state),revision};},write=(c,expected,next)=>{if(expected!==revision)return false;state=copy(next);revision++;writes++;return true;};
  const catalog=ids=>ids.map(id=>({id}));
  const director=createDirectorAssistant({directions:catalog(["neutral","guarded","curious","uneasy","resolved"]),gestures:catalog(["none","listen"]),motions:catalog(["hold","wave"]),blocking:catalog(["dialogue","distance"]),copy});
  const forbidden=()=>{throw Error("unrelated adapter invoked");},adapters={director,mentor:{advise:forbidden}};
  for(const [kind,key] of Object.entries({camera:"camera-shots",lighting:"lighting-shots",sound:"sound-mix",script:"script-scene",editing:"editing-timeline",post:"post-decision"}))adapters[kind]={propose:forbidden,actions:{["film:"+key]:forbidden}};
  const workspace=createFilmWorkspace({read,write,authorize,copy,teamFactory:createFilmTeam,adapters}),language=createFilmLanguage({read,authorize,workspace,adapters,copy});
  return {request:(text=reviewCmd,extra={})=>language.interpret({actor:"director",project:"film-1",revision,text,...extra}),workspace,state:()=>copy(state),reads:()=>reads,writes:()=>writes,deny:k=>denied.add(k),edit:()=>{state.scene.lines[0].text+="!";revision++;},apply:id=>workspace.apply({actor:"director",id}),undo:id=>workspace.undo({actor:"director",id})};
 }
 test("exact commands, no negated or compound request",()=>{eq(dialogueDramaturgyCommand(reviewCmd),"review");eq(dialogueDramaturgyCommand(proposalCmd),"proposal");eq(dialogueDramaturgyCommand("Ikke "+proposalCmd),null);eq(dialogueDramaturgyCommand(proposalCmd+"; endre dialogen"),null);});
 test("complete timeline and silent beat",()=>{const r=review();eq(r.beats.length,8);eq(r.duration,24);eq(r.beats.map(b=>[b.start,b.end]),Array.from({length:8},(_,i)=>[3*i,3*i+3]));eq(r.beats.at(-1).kind,"silence");});
 test("observations reference literal dialogue and role",()=>{for(const o of review().observations){const l=scene.lines[o.evidence.index];eq(o.evidence.quote,l.text);eq(o.evidence.role,l.role);}});
 test("distinguish five explicit cue types",()=>eq(review().beats.slice(0,6).map(b=>b.kind),["question","explicit-refusal","explicit-uncertainty","explicit-disclosure","explicit-decision","explicit-decision"]));
 test("candidate turns tentative, not asserted as facts",()=>{const r=review();eq(r.candidates.map(b=>b.index),[1,3,4,5]);ok(r.candidates.every(b=>b.certainty==="possible"));});
 test("negated refusal not classified",()=>eq(kind("Jeg nekter ikke."),"unclassified"));
 test("Norwegian decision with å recognized",()=>eq(kind("Jeg velger å gå."),"explicit-decision"));
 test("questions do not become direction",()=>eq(kind("Jeg har bestemt meg?"),"question"));
 test("conditional and contrastive clauses abstain",()=>{eq(kind("Jeg vil ikke hvis du går."),"ambiguous");eq(kind("Jeg har bestemt meg, men kanskje ikke."),"ambiguous");});
 test("quotation, hypothetical and uncertain wording abstain",()=>{for(const t of ['Jeg er redd for at han sa at vi må gå.','«Jeg er redd», sa hun.','Jeg er redd, kanskje.'])eq(kind(t),"ambiguous");});
 test("ordinary dialogue unclassified",()=>eq(kind("Nøkkelen ligger på bordet."),"unclassified"));
 test("malformed or oversized scene rejected",()=>{eq(review({lines:[null]}).status,"clarify");eq(review({lines:[line("x".repeat(241))]}).status,"clarify");eq(review({lines:[line("hei","A","inherit",1)]}).status,"clarify");});
 test("suggestions limited to clear unassigned cues",()=>{const p=planDialogueDirection(scene);eq(p.steps.map(x=>[x.args.index,x.args.value]),[[1,"guarded"],[2,"uneasy"],[5,"resolved"]]);eq(p.preserved,[5]);eq(p.unresolved,[1,4,7]);});
 test("no forced interpretation for unclassified scene",()=>eq(planDialogueDirection({lines:[line("Det er en stol.")]}).status,"no-change"));
 test("pure deterministic analysis",()=>{const before=copy(scene);eq(review(),review());eq(scene,before);});
 test("authorized review no director permission needed",()=>{const f=fixture();f.deny("film:director-cue");const p=f.request();eq(p.readOnly,true);eq(p.project,"film-1");eq(f.writes(),0);});
 test("review authorization before read",()=>{const f=fixture();f.deny("film:analysis:script");throws(()=>f.request(),"forbidden");eq(f.reads(),0);});
 test("proposal authorization before read",()=>{const f=fixture();f.deny("film:director-cue");throws(()=>f.request(proposalCmd),"forbidden");eq(f.reads(),0);});
 test("actual preview contains evidence and exact deltas",()=>{const f=fixture(),before=f.state(),p=f.request(proposalCmd);eq(p.scope,"dialogue-grounded-direction");eq(p.changes.length,3);eq(p.review.observations,review().observations);eq(f.state(),before);eq(f.writes(),0);});
 test("atomic apply and exact undo",()=>{const f=fixture(),before=f.state(),p=f.request(proposalCmd);f.apply(p.id);const after=f.state(),expected=copy(before);for(const c of p.changes){const host=c.path.slice(0,-1).reduce((o,k)=>o[k],expected);host[c.path.at(-1)]=c.after;}eq(after,expected);eq(f.writes(),1);f.undo(p.id);eq(f.state(),before);});
 test("edited dialogue invalidates old proposal",()=>{const f=fixture(),p=f.request(proposalCmd);f.edit();const before=f.state();throws(()=>f.apply(p.id),"stale proposal");eq(f.state(),before);eq(f.writes(),0);});
 test("existing scene performance routing",()=>{const f=fixture(),p=f.request("Bygg opp spenningen gjennom scenen");eq(p.scope,"whole-scene");});
 test("existing single cue routing",()=>{const f=fixture(),p=f.request("Spill mer urolig",{index:0,role:"A"});eq(p.status,"preview");eq(p.changes[0].after,"uneasy");});
 return results;
}
for(const t of checks({dialogueDramaturgyCommand,reviewDialogueDramaturgy,planDialogueDirection,createDirectorAssistant,createFilmTeam,createFilmWorkspace,createFilmLanguage})){assert.ok(t.pass,t.name+": "+t.error);console.log("PASS "+t.name);}

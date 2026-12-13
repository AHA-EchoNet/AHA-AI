import test from 'node:test';
import assert from 'node:assert/strict';
import * as m0 from './engine.mjs';
import * as m1 from './language.mjs';
import * as m2 from './music-studio.mjs';
import * as m3 from './music-studio-rc2.mjs';
import * as m4 from './assistant-gateway.mjs';
function integration(modules,clone){
const {createEngine}=modules.engine,{interpretNorwegian}=modules.language,{createMusicStudio}=modules["music-studio"],{createMusicStudioRC2}=modules["music-studio-rc2"],{createAssistantGateway}=modules["assistant-gateway"];
const studio=createMusicStudioRC2(createMusicStudio()),ctx={actor:'alice',world:'music',project:'demo'};
let state=studio.createProject(),revision=0;
const authorize=(actor,p,c)=>actor===ctx.actor&&c.world===ctx.world&&c.project===ctx.project;
const read=c=>({...c,revision,state:clone(state)});
const engine=createEngine({read,authorize,actions:studio.actions,write:(c,r,s)=>{if(r!==revision)return false;state=clone(s);revision++;return true;}});
const api=createAssistantGateway({authorize,read,engine,language:interpretNorwegian,music:studio});
const out=[];const test=(name,f)=>{try{f();out.push({name,pass:true})}catch(e){out.push({name,pass:false,error:String(e)})}};
const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(`Expected ${JSON.stringify(b)}, got ${JSON.stringify(a)}`)};
const propose=text=>api.propose({...ctx,text});const apply=p=>api.apply({...ctx,id:p.id,confirmed:true});
test('add bass through gateway',()=>{const p=propose('Legg til synthbass');eq(p.status,'preview');eq(state.tracks.length,3);apply(p);eq(state.tracks.length,4);});
test('arrangement through gateway',()=>{apply(propose('Sett arrangementet til 4 takter'));eq(state.bars,4);});
test('melody through gateway',()=>{const p=propose('Sett bassen til C2 E2 G2 C3 C2');eq(state.tracks[3].notes,[]);apply(p);eq(state.tracks[3].notes[4].step,16);});
test('undo restores melodic data',()=>{const p=propose('Sett bassen til C3');apply(p);eq(state.tracks[3].notes.length,1);api.undo({...ctx,id:p.id});eq(state.tracks[3].notes.length,5);});
test('reject destructive shortening',()=>{eq(propose('Sett arrangementet til 1 takter').status,'clarify');eq(state.bars,4);});
test('chord through gateway',()=>{apply(propose('Legg til pad'));apply(propose('Sett paden til C4+E4+G4'));eq(state.tracks[4].notes.map(n=>n.pitch),[60,64,67]);});
return out;
}
const modules={"engine":m0,"language":m1,"music-studio":m2,"music-studio-rc2":m3,"assistant-gateway":m4};
for(const c of integration(modules,structuredClone))test(c.name,()=>assert.ok(c.pass,c.error));

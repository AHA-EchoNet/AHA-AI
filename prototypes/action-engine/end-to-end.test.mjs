import test from 'node:test';
import assert from 'node:assert/strict';
import * as m0 from './engine.mjs';
import * as m1 from './language.mjs';
import * as m2 from './music-studio.mjs';
import * as m3 from './assistant-gateway.mjs';
function e2e(modules,clone){
 const {createEngine}=modules.engine,{interpretNorwegian}=modules.language,{createMusicStudio}=modules["music-studio"],{createAssistantGateway}=modules["assistant-gateway"];
 const studio=createMusicStudio();
 function setup(){
  const data={music:{revision:0,state:studio.createProject()},film:{revision:0,state:{musicDb:-6}},fm:{revision:0,state:{width:50}}};
  const read=({world,project})=>({world,project,revision:data[world].revision,state:clone(data[world].state)});
  const authorize=(actor,permission,{project})=>actor==='alice'&&project==='demo';
  const engine=createEngine({read,authorize,write:({world},rev,state)=>{if(data[world].revision!==rev)return false;data[world]={revision:rev+1,state:clone(state)};return true;},actions:{...studio.actions,'film:music':(s,a)=>({state:{...s,musicDb:a.db},explanation:'film mix'}),'fm:width':(s,a)=>({state:{...s,width:a.width},explanation:'FM width demo'})}});
  return {data,api:createAssistantGateway({authorize,read,engine,language:interpretNorwegian,music:studio})};
 }
 const out=[];const test=(name,fn)=>{try{fn();out.push({name,pass:true})}catch(e){out.push({name,pass:false,error:String(e)})}};
 const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(`Expected ${JSON.stringify(b)}, got ${JSON.stringify(a)}`)};
 const throws=(fn,msg)=>{try{fn()}catch(e){if(e.message===msg)return;throw e}throw Error('Expected '+msg)};
 const req={actor:'alice',project:'demo',world:'music'};
 test('music text preview changes nothing',()=>{const {api,data}=setup();const p=api.propose({...req,text:'Sett tempoet til 130 BPM'});eq(p.status,'preview');eq(p.after.bpm,130);eq(data.music.state.bpm,124)});
 test('confirmed music change and undo',()=>{const {api,data}=setup();const p=api.propose({...req,text:'Demp basstrommen med 3 dB'});eq(p.after.tracks[0].gainDb,-15);api.apply({...req,id:p.id,confirmed:true});eq(data.music.state.tracks[0].gainDb,-15);api.undo({...req,id:p.id});eq(data.music.state.tracks[0].gainDb,-12)});
 test('rhythm command changes exact steps',()=>{const {api,data}=setup();const p=api.propose({...req,text:'Sett basstrommen på trinn 1, 7'});api.apply({...req,id:p.id,confirmed:true});eq(data.music.state.tracks[0].steps,[1,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0])});
 test('film isolated from music and FM',()=>{const {api,data}=setup();const r={...req,world:'film'};const p=api.propose({...r,text:'Demp musikken'});api.apply({...r,id:p.id,confirmed:true});eq(data.film.state.musicDb,-9);eq(data.music.state.bpm,124);eq(data.fm.state.width,50)});
 test('FM demo isolated',()=>{const {api,data}=setup();const r={...req,world:'fm'};const p=api.propose({...r,text:'Spill bredere'});api.apply({...r,id:p.id,confirmed:true});eq(data.fm.state.width,60);eq(data.film.state.musicDb,-6)});
 test('stale proposals rejected',()=>{const {api}=setup();const a=api.propose({...req,text:'Sett tempoet til 130 BPM'}),b=api.propose({...req,text:'Sett tempoet til 140 BPM'});api.apply({...req,id:a.id,confirmed:true});throws(()=>api.apply({...req,id:b.id,confirmed:true}),'stale proposal')});
 test('cross-world receipt rejected',()=>{const {api}=setup();const p=api.propose({...req,text:'Sett tempoet til 130 BPM'});throws(()=>api.apply({...req,world:'film',id:p.id,confirmed:true}),'invalid receipt')});
 test('confirmation mandatory',()=>{const {api}=setup();const p=api.propose({...req,text:'Sett tempoet til 130 BPM'});throws(()=>api.apply({...req,id:p.id}),'confirmation required')});
 test('wrong actor forbidden',()=>{const {api}=setup();throws(()=>api.propose({...req,actor:'bob',text:'Sett tempoet til 130 BPM'}),'forbidden')});
 test('unknown text never changes state',()=>{const {api,data}=setup();eq(api.propose({...req,text:'slett alt'}).status,'clarify');eq(data.music.state.bpm,124)});
 return out;
}
const modules={"engine":m0,"language":m1,"music-studio":m2,"assistant-gateway":m3};
for(const c of e2e(modules,structuredClone))test(c.name,()=>assert.ok(c.pass,c.error));

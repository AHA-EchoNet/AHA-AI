import test from 'node:test';
import assert from 'node:assert/strict';
import {createRenderPlan,encodePcmWav,renderMusicWav} from './music-wav-export.mjs';
async function checks({createRenderPlan:plan,encodePcmWav:encode,renderMusicWav:render}){
 const results=[],test=async(name,fn)=>{try{await fn();results.push({name,pass:true})}catch(e){results.push({name,pass:false,error:String(e)})}},eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error('values differ')},ok=x=>{if(!x)throw Error('assertion failed')};
 const studio={actions:{'music:studio':()=>({})},stepsFor:t=>t.steps,effects:()=>({}),synth:()=>({}),transitionsAt:(s,i)=>i===0?[{kind:'impact',bar:1,duration:.8,gainDb:-18}]:[]};
 const state={bpm:40,bars:64,swing:0,tracks:[{id:'kick',instrument:'kick',gainDb:-12,steps:[1,...Array(15).fill(0)]},{id:'bass',instrument:'bass',gainDb:-18,notes:[{pitch:48,step:0,length:4,velocity:.7}]}]};
 await test('64 bars at minimum tempo 44.1 kHz',()=>eq(plan(studio,state,{longExport:true}).frames,17110800));
 await test('64 bars at minimum tempo 48 kHz',()=>eq(plan(studio,state,{longExport:true,sampleRate:48000}).frames,18624000));
 await test('short rendering limit preserved',()=>{let rejected=false;try{plan(studio,state)}catch{rejected=true}ok(rejected)});
 await test('long rendering still bounded',()=>{let rejected=false;try{plan(studio,{...state,bars:128},{longExport:true})}catch{rejected=true}ok(rejected)});
 function setup(){
  const calls=[];class OfflineContext{constructor(c,n,r){this.sampleRate=r;this.destination={};calls.push(['context',c,n,r])}createGain(){return {gain:{value:0},connect(){},disconnect(){}}}async startRendering(){return {numberOfChannels:2,sampleRate:this.sampleRate,length:2,getChannelData:()=>[0,.1]}}}
  const args={studio,state:{...state,bars:1,bpm:120},OfflineContext,createTrackBus:(a,t)=>({input:t.id,dispose(){calls.push(['dispose',t.id])}}),createDrumVoice:(a,t)=>({start(){calls.push(['drum',t.id])}}),createSynthVoice:(a,p,n,o)=>({start(){calls.push(['note',o.destination])}}),createTransitionVoice:()=>({start(){calls.push(['fx'])}})};
  return {args,calls};
 }
 await test('full mix includes all tracks and FX',async()=>{const {args,calls}=setup(),r=await render(args);eq(r.events,3);ok(calls.some(c=>c[0]==='fx'))});
 await test('instrument stem excludes others and FX',async()=>{const {args,calls}=setup(),r=await render({...args,trackId:'bass'});eq(r.events,1);eq(calls.filter(c=>['drum','note','fx'].includes(c[0])),[['note','bass']])});
 await test('FX stem excludes all instruments',async()=>{const {args,calls}=setup(),r=await render({...args,fxOnly:true});eq(r.events,1);eq(calls.filter(c=>['drum','note','fx'].includes(c[0])),[['fx']])});
 await test('stem time alignment',async()=>{const {args}=setup(),a=await render(args),b=await render({...args,trackId:'kick'}),c=await render({...args,fxOnly:true});eq([a.duration,a.bytes.length],[b.duration,b.bytes.length]);eq([a.duration,a.bytes.length],[c.duration,c.bytes.length])});
 await test('48 kHz PCM header',async()=>{const {args}=setup(),r=await render({...args,sampleRate:48000,longExport:true});eq(new DataView(r.bytes.buffer).getUint32(24,true),48000)});
 await test('long analysis disallowed',async()=>{const {args}=setup();let rejected=false;try{await render({...args,longExport:true,analyzeBuffer:()=>({})})}catch{rejected=true}ok(rejected)});
 await test('mutually exclusive stems rejected',async()=>{const {args}=setup();let rejected=false;try{await render({...args,fxOnly:true,trackId:'kick'})}catch{rejected=true}ok(rejected)});
 await test('unknown track rejected',async()=>{const {args}=setup();let rejected=false;try{await render({...args,trackId:'unknown'})}catch{rejected=true}ok(rejected)});
 return results;
}
for(const c of await checks({createRenderPlan,encodePcmWav,renderMusicWav}))test(c.name,()=>assert.ok(c.pass,c.error));

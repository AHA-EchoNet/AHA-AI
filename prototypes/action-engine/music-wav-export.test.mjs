import test from 'node:test';
import assert from 'node:assert/strict';
import {createRenderPlan,encodePcmWav,createDrumVoice} from './music-wav-export.mjs';
function checks(plan,encode,drum){
 const out=[];const test=(name,f)=>{try{f();out.push({name,pass:true})}catch(e){out.push({name,pass:false,error:String(e)})}};
 const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(JSON.stringify([a,b]))};
 const studio={actions:{'music:studio':()=>({})},stepsFor:(t,b)=>t.variations?.[b]??t.steps};
 const state={bpm:120,swing:20,bars:2,tracks:[{id:'kick',instrument:'kick',gainDb:-12,muted:false,steps:[1,1,...Array(14).fill(0)],variations:{2:[0,0,1,...Array(13).fill(0)]}},{id:'bass',instrument:'bass',gainDb:-18,muted:false,notes:[{pitch:48,step:1,length:3,velocity:.75}]},{id:'pad',instrument:'pad',gainDb:-18,muted:true,notes:[]}]};
 const p=()=>plan(studio,state);const rounded=n=>Math.round(n*1000)/1000;
 test('render arrangement length',()=>eq(p().arrangementSeconds,4));
 test('tail duration and sample frames',()=>eq([p().duration,p().frames],[8,352800]));
 test('drum swing and variation timing',()=>eq(p().events.filter(e=>e.type==='drum').map(e=>rounded(e.time)),[0,.15,2.25]));
 test('note swing duration',()=>{const e=p().events.find(e=>e.type==='note');eq([rounded(e.time),rounded(e.duration)],[.15,.35])});
 test('muted track excluded',()=>eq(p().tracks.map(t=>t.id),['kick','bass']));
 test('plan detached',()=>{p().tracks[0].steps[0]=0;eq(state.tracks[0].steps[0],1)});
 test('bad sample rate rejected',()=>{let caught=false;try{plan(studio,state,{sampleRate:12})}catch{caught=true}eq(caught,true)});
 const audio={numberOfChannels:2,sampleRate:44100,length:3,getChannelData:c=>c===0?[-1,0,.5]:[1,-.5,1.2]};
 const wav=()=>encode(audio);const view=()=>new DataView(wav().bytes.buffer);
 test('RIFF WAVE signatures',()=>eq([String.fromCharCode(...wav().bytes.slice(0,4)),String.fromCharCode(...wav().bytes.slice(8,12))],['RIFF','WAVE']));
 test('PCM header',()=>{const d=view();eq([d.getUint16(20,true),d.getUint16(22,true),d.getUint32(24,true),d.getUint16(34,true)],[1,2,44100,16])});
 test('chunk lengths',()=>{const d=view();eq([d.getUint32(4,true),d.getUint32(40,true)],[48,12])});
 test('interleaved signed PCM',()=>{const d=view();eq(Array.from({length:6},(_,i)=>d.getInt16(44+i*2,true)),[-32768,32767,0,-16384,16384,32767])});
 test('clipping counted',()=>eq([wav().clippedSamples,wav().peak],[1,1.2]));
 test('nonfinite samples rejected',()=>{let caught=false;try{encode({...audio,getChannelData:()=>[0,NaN,0]})}catch{caught=true}eq(caught,true)});
 test('muted drum not scheduled',()=>eq(drum({}, {...state.tracks[0],muted:true},0,{}),null));
 test('unsupported drum not scheduled',()=>eq(drum({}, {...state.tracks[0],instrument:'unknown'},0,{}),null));
 return out;
}
for(const c of checks(createRenderPlan,encodePcmWav,createDrumVoice))test(c.name,()=>assert.ok(c.pass,c.error));

import test from 'node:test';
import assert from 'node:assert/strict';
import {createStemPackage,createStoredZip} from './music-stem-package.mjs';
async function checks({createStemPackage:factory,createStoredZip:zip}){
 const out=[],test=async(name,fn)=>{try{await fn();out.push({name,pass:true})}catch(e){out.push({name,pass:false,error:String(e)})}},eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error('values differ')},ok=x=>{if(!x)throw Error('assertion failed')};
 const state={bpm:120,bars:1,tracks:[{id:'kick'},{id:'bass'}]},calls=[],studio={transitionsAt:()=>[{kind:'impact'}]};
 const createRenderPlan=(s,st,o)=>({tracks:st.tracks,frames:8,duration:8/o.sampleRate});
 const render=async(st,o)=>{calls.push({state:JSON.stringify(st),options:o});return {bytes:new Uint8Array(76),clippedSamples:0}};
 const p=factory({studio,createRenderPlan,render,serialize:JSON.stringify,makeArchive:zip});
 await test('mix stems and FX planned',()=>eq(p.plan(state).sources.map(x=>x.name),['mix.wav','stem-01-kick.wav','stem-02-bass.wav','stem-fx.wav']));
 await test('all WAV files time aligned and sequential',async()=>{calls.length=0;const r=await p.build(state);eq(r.status,'ready');eq(r.manifest.files.map(x=>x.bytes),[76,76,76,76]);eq(calls.map(x=>[x.options.trackId??null,x.options.fxOnly]),[[null,false],['kick',false],['bass',false],[null,true]]);});
 await test('manifest format',async()=>{const r=await p.build(state,{sampleRate:48000});eq([r.manifest.sampleRate,r.manifest.channels,r.manifest.bitsPerSample,r.manifest.frames],[48000,2,16,8])});
 await test('project unchanged',async()=>{const before=JSON.stringify(state);await p.build(state);eq(JSON.stringify(state),before)});
 await test('progress after each render',async()=>{const progress=[];await p.build(state,{onProgress:(n,t)=>progress.push([n,t])});eq(progress,[[1,4],[2,4],[3,4],[4,4]])});
 await test('cancel before render',async()=>{calls.length=0;eq((await p.build(state,{isCancelled:()=>true})).status,'cancelled');eq(calls.length,0)});
 await test('cancel after first render',async()=>{calls.length=0;eq((await p.build(state,{isCancelled:()=>calls.length>0})).status,'cancelled');eq(calls.length,1)});
 await test('over-budget rejected before render',async()=>{calls.length=0;const x=factory({studio,createRenderPlan,render,serialize:JSON.stringify,makeArchive:zip,limitBytes:20});eq(x.plan(state).allowed,false);let denied=false;try{await x.build(state)}catch{denied=true}ok(denied);eq(calls.length,0)});
 await test('malformed render rejected',async()=>{const x=factory({studio,createRenderPlan,render:async()=>({bytes:new Uint8Array(1)}),serialize:JSON.stringify,makeArchive:zip});let denied=false;try{await x.build(state)}catch{denied=true}ok(denied)});
 await test('frozen snapshot during async rendering',async()=>{const st=JSON.parse(JSON.stringify(state));calls.length=0;await p.build(st,{onProgress:()=>{st.bpm=999}});ok(calls.every(x=>JSON.parse(x.state).bpm===120))});
 const data=Uint8Array.from([49,50,51,52,53,54,55,56,57]);
 await test('ZIP CRC32 known vector',()=>{const z=zip([{name:'test.txt',bytes:data}]);eq(new DataView(z.parts[0].buffer).getUint32(14,true),0xcbf43926)});
 await test('ZIP local and central headers',()=>{const z=zip([{name:'test.txt',bytes:data}]);eq(z.parts.map(x=>x.length),[38,9,54,22]);eq(new DataView(z.parts[0].buffer).getUint32(0,true),0x04034b50);eq(new DataView(z.parts[2].buffer).getUint32(0,true),0x02014b50);eq(new DataView(z.parts[3].buffer).getUint32(0,true),0x06054b50);eq(z.size,123)});
 await test('ZIP central offset and total entries',()=>{const z=zip([{name:'a',bytes:data},{name:'b',bytes:data}]);const end=new DataView(z.parts.at(-1).buffer);eq(end.getUint16(10,true),2);eq(end.getUint32(16,true),80);eq(new DataView(z.parts[5].buffer).getUint32(42,true),40)});
 await test('ZIP duplicate and unsafe name rejected',()=>{for(const files of [[{name:'../a',bytes:data}],[{name:'a',bytes:data},{name:'a',bytes:data}]]){let denied=false;try{zip(files)}catch{denied=true}ok(denied)}});
 await test('ZIP size limit',()=>{let denied=false;try{zip([{name:'a',bytes:data}],{limitBytes:20})}catch{denied=true}ok(denied)});
 await test('archive includes project and manifest',async()=>{const r=await p.build(state);const count=new DataView(r.archive.parts.at(-1).buffer).getUint16(10,true);eq(count,6)});
 return out;
}
for(const c of await checks({createStemPackage,createStoredZip}))test(c.name,()=>assert.ok(c.pass,c.error));

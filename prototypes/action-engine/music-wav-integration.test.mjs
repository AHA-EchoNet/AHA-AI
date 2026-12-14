import test from 'node:test';
import assert from 'node:assert/strict';
import {renderMusicWav} from './music-wav-export.mjs';
async function checks(render){
 const results=[];const test=async(name,fn)=>{try{await fn();results.push({name,pass:true})}catch(e){results.push({name,pass:false,error:String(e)})}};
 const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(JSON.stringify([a,b]))};
 function setup(fail=false){
  const calls=[];const studio={actions:{'music:studio':()=>({})},stepsFor:t=>t.steps,effects:t=>({reverb:t.instrument==='bass'?25:0}),synth:()=>({wave:'triangle',cutoff:450})};
  const state={bpm:120,swing:0,bars:1,tracks:[{id:'kick',instrument:'kick',gainDb:-12,muted:false,steps:[1,...Array(15).fill(0)]},{id:'bass',instrument:'bass',gainDb:-18,muted:false,notes:[{pitch:48,step:4,length:4,velocity:.75}]},{id:'pad',instrument:'pad',gainDb:-18,muted:true,notes:[]}]};
  class OfflineContext{
   constructor(channels,frames,rate){calls.push(['context',channels,frames,rate]);this.destination={id:'dest'};this.sampleRate=rate;}
   createGain(){return {gain:{value:0},connect:()=>calls.push(['master-connect']),disconnect:()=>calls.push(['master-disconnect'])};}
   async startRendering(){calls.push(['render']);if(fail)throw Error('render failed');return {numberOfChannels:2,sampleRate:this.sampleRate,length:2,getChannelData:()=>[0,.1]};}
  }
  const createTrackBus=(audio,t,e,master)=>{calls.push(['bus',t.id,e.reverb,master.gain.value]);return {input:t.id,dispose:()=>calls.push(['dispose',t.id])}};
  const createDrumVoice=(audio,t,time,dest,random)=>({start:()=>calls.push(['drum',t.id,time,dest,random()])});
  const createSynthVoice=(audio,patch,n,options)=>({start:()=>calls.push(['note',patch.cutoff,n.pitch,options.time,options.duration,options.destination])});
  return {calls,args:{studio,state,OfflineContext,createTrackBus,createDrumVoice,createSynthVoice}};
 }
 await test('stereo offline context sized to arrangement and tail',async()=>{const s=setup();await render(s.args);eq(s.calls[0],['context',2,264600,44100]);});
 await test('actual mix and synth settings routed',async()=>{const s=setup();await render(s.args);eq(s.calls.filter(c=>c[0]==='bus'),[['bus','kick',0,.45],['bus','bass',25,.45]]);eq(s.calls.find(c=>c[0]==='note'),['note',450,48,.5,.5,'bass']);});
 await test('deterministic percussion noise seed',async()=>{const a=setup(),b=setup();await render(a.args);await render(b.args);eq(a.calls.find(c=>c[0]==='drum'),b.calls.find(c=>c[0]==='drum'));});
 await test('render result encoded with metadata',async()=>{const s=setup(),r=await render(s.args);eq([r.bytes.length,r.events,r.duration,r.clippedSamples],[52,2,6,0]);});
 await test('cleanup after renderer failure',async()=>{const s=setup(true);let caught=false;try{await render(s.args)}catch(e){caught=e.message==='render failed'}eq(caught,true);eq(s.calls.filter(c=>c[0]==='dispose'),[['dispose','kick'],['dispose','bass']]);eq(s.calls.at(-1),['master-disconnect']);});
 return results;
}
for(const c of await checks(renderMusicWav))test(c.name,()=>assert.ok(c.pass,c.error));

import test from 'node:test';
import assert from 'node:assert/strict';
import {createTrackBus} from './music-audio-mixer.mjs';
function checks(factory){
 const results=[];const test=(name,f)=>{try{f();results.push({name,pass:true})}catch(e){results.push({name,pass:false,error:String(e)})}};
 const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(JSON.stringify([a,b]))};
 function setup(effects={}){
  const nodes=[];function make(type){const n={type,connections:[],disconnected:false,gain:{value:0},frequency:{value:0},Q:{value:0},threshold:{value:0},ratio:{value:0},knee:{value:0},attack:{value:0},release:{value:0},pan:{value:0},delayTime:{value:0},connect(target){this.connections.push(target);return target;},disconnect(){this.disconnected=true;}};nodes.push(n);return n;}
  const dest={type:'destination'},audio={destination:dest,sampleRate:100,createGain:()=>make('gain'),createBiquadFilter:()=>make('filter'),createDynamicsCompressor:()=>make('compressor'),createStereoPanner:()=>make('pan'),createConvolver:()=>make('convolver'),createDelay:()=>make('delay'),createBuffer:(channels,length)=>{const data=Array.from({length:channels},()=>new Float32Array(length));return {getChannelData:i=>data[i]};}};
  const e={lowDb:-3,midDb:2,highDb:4,thresholdDb:-18,ratio:4,reverb:0,delay:0,delayMs:300,...effects};
  const bus=factory(audio,{pan:-25},e);
  return {nodes,bus,dest};
 }
 test('three EQ filters',()=>{const x=setup();eq(x.nodes.filter(n=>['lowshelf','peaking','highshelf'].includes(n.type)).map(n=>n.gain.value),[-3,2,4]);});
 test('compressor values',()=>{const n=setup().nodes.find(n=>n.type==='compressor');eq([n.threshold.value,n.ratio.value],[-18,4]);});
 test('pan value',()=>eq(setup().nodes.find(n=>n.type==='pan').pan.value,-.25));
 test('no wet nodes on default mix',()=>eq(setup().nodes.filter(n=>['convolver','delay'].includes(n.type)).length,0));
 test('reverb and delay nodes',()=>{const x=setup({reverb:20,delay:30});eq(x.nodes.filter(n=>['convolver','delay'].includes(n.type)).length,2);eq(x.nodes.find(n=>n.type==='delay').delayTime.value,.3);});
 test('wet dry gain budget',()=>{const x=setup({reverb:20,delay:30});const pan=x.nodes.find(n=>n.type==='pan');const dry=pan.connections.find(n=>n.type==='gain');const wet=pan.connections.filter(n=>['convolver','delay'].includes(n.type)).map(n=>n.connections[0].gain.value);eq(Math.round((dry.gain.value+wet.reduce((a,b)=>a+b,0))*1000),1000);});
 test('disposes all created nodes',()=>{const x=setup({reverb:20,delay:30});x.bus.dispose();eq(x.nodes.every(n=>n.disconnected),true);});
 test('one output to destination',()=>{const x=setup({reverb:20,delay:30});eq(x.nodes.filter(n=>n.connections.includes(x.dest)).length,1);});
 return results;
}
for(const c of checks(createTrackBus))test(c.name,()=>assert.ok(c.pass,c.error));

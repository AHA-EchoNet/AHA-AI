import test from 'node:test';
import assert from 'node:assert/strict';
import {createTrackBus} from './music-audio-mixer.mjs';
function checks(factory){
 const out=[];const test=(name,fn)=>{try{fn();out.push({name,pass:true})}catch(e){out.push({name,pass:false,error:String(e)})}};
 const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(JSON.stringify([a,b]))};
 function setup(){
  const nodes=[],param=()=>({value:0,calls:[],cancelScheduledValues(t){this.calls.push(['cancel',t])},setTargetAtTime(v,t,s){this.calls.push(['target',v,t,s])},setValueAtTime(v,t){this.calls.push(['set',v,t])},linearRampToValueAtTime(v,t){this.calls.push(['ramp',v,t])}});
  const make=type=>{const n={type,connections:[],gain:param(),frequency:param(),Q:param(),threshold:param(),ratio:param(),knee:param(),attack:param(),release:param(),pan:param(),delayTime:param(),connect(t){this.connections.push(t)},disconnect(){this.disconnected=true},getFloatTimeDomainData(a){a[0]=.25;a[1]=-.5;}};nodes.push(n);return n;};
  const audio={sampleRate:44100,destination:{},createGain:()=>make('gain'),createBiquadFilter:()=>make('filter'),createDynamicsCompressor:()=>make('compressor'),createStereoPanner:()=>make('pan'),createAnalyser:()=>make('analyser')};
  const track={gainDb:-12,pan:0},fx={lowDb:0,midDb:0,highDb:0,thresholdDb:0,ratio:1,reverb:0,delay:0,delayMs:250};
  const bus=factory(audio,track,fx,audio.destination,{meter:true,live:true,audible:false});
  const gate=nodes.find(n=>n.connections.includes(audio.destination));
  return {bus,nodes,gate,track,fx,audio};
 }
 test('initial fader and muted gate',()=>{const x=setup();eq(x.bus.input.gain.value,10**(-12/20));eq(x.gate.gain.value,0)});
 test('live gain and gate ramp without new nodes',()=>{const x=setup(),count=x.nodes.length;x.bus.updateMix({gainDb:-24,pan:30},x.fx,true,1);eq(x.bus.input.gain.calls.at(-1),['target',10**(-24/20),1,.012]);eq(x.gate.gain.calls.at(-1),['target',1,1,.012]);eq(x.nodes.length,count)});
 test('all three EQ bands updated',()=>{const x=setup();x.bus.updateMix(x.track,{...x.fx,lowDb:3,midDb:-2,highDb:6},true,1);eq(x.nodes.filter(n=>['lowshelf','peaking','highshelf'].includes(n.type)).map(n=>n.gain.calls.at(-1)[1]),[3,-2,6])});
 test('pan updates unless automated',()=>{const x=setup(),p=x.nodes.find(n=>n.type==='pan').pan;x.bus.updateMix({gainDb:-12,pan:30},x.fx,true,1);eq(p.calls.at(-1),['target',.3,1,.012]);const len=p.calls.length;x.bus.updateMix({gainDb:-12,pan:60,automation:{pan:[{bar:1,value:0}]}},x.fx,true,2);eq(p.calls.length,len)});
 test('meter reads actual peak',()=>eq(setup().bus.level(),.5));
 test('meter connected after mute gate',()=>{const x=setup();eq(x.gate.connections.some(n=>n.type==='analyser'),true)});
 test('all nodes disposed',()=>{const x=setup();x.bus.dispose();eq(x.nodes.every(n=>n.disconnected),true)});
 return out;
}
for(const c of checks(createTrackBus))test(c.name,()=>assert.ok(c.pass,c.error));

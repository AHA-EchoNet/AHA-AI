import test from 'node:test';
import assert from 'node:assert/strict';
import {createSynthVoice} from './music-synth-voice.mjs';
function checks(factory){
 const results=[];const test=(name,f)=>{try{f();results.push({name,pass:true})}catch(e){results.push({name,pass:false,error:String(e)})}};
 const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(JSON.stringify([a,b]))};
 function setup(overrides={},duration=.5){
  const nodes=[];const param=()=>({value:0,events:[],setValueAtTime(v,t){this.events.push(['set',v,t])},linearRampToValueAtTime(v,t){this.events.push(['ramp',v,t])}});
  const node=kind=>{const n={kind,connections:[],frequency:param(),Q:param(),gain:param(),connect(x){this.connections.push(x)},start(t){this.started=t},stop(t){this.stopped=t}};nodes.push(n);return n;};
  const audio={sampleRate:48000,createOscillator:()=>node('osc'),createGain:()=>node('gain'),createBiquadFilter:()=>node('filter')};
  const p={wave:'triangle',cutoff:600,resonance:2,attack:20,decay:100,sustain:60,release:250,lfoRate:2,lfoDepth:0,...overrides};
  const voice=factory(audio,p,{pitch:69},{time:1,duration,volume:.1,destination:{kind:'bus'}});
  return {nodes,voice};
 }
 test('oscillator pitch and waveform',()=>{const x=setup();eq(x.voice.source.type,'triangle');eq(x.voice.source.frequency.events,[['set',440,1]])});
 test('lowpass cutoff and resonance',()=>{const f=setup().nodes.find(n=>n.kind==='filter');eq([f.type,f.frequency.events[0][1],f.Q.value],['lowpass',600,2])});
 test('ADSR scheduled through release',()=>{const g=setup().nodes.find(n=>n.kind==='gain');eq(g.gain.events.map(e=>e[1]),[0,.1,.06,.06,0]);eq(g.gain.events.at(-1)[2],1.75)});
 test('short note envelope monotonic',()=>{const g=setup({attack:1000},.05).nodes.find(n=>n.kind==='gain');const ts=g.gain.events.map(e=>e[2]);eq(ts.every((t,i)=>i===0||t>=ts[i-1]),true)});
 test('no LFO by default',()=>eq(setup().voice.lfo,null));
 test('LFO modulates cutoff',()=>{const x=setup({lfoDepth:100});eq(x.voice.lfo.frequency.events[0][1],2);eq(x.nodes.at(-1).gain.value,100);eq(x.nodes.at(-1).connections[0],x.nodes.find(n=>n.kind==='filter').frequency)});
 test('LFO stays within positive frequency range',()=>eq(setup({cutoff:80,lfoDepth:1000}).nodes.at(-1).gain.value,60));
 test('oscillator and LFO stop together',()=>{const x=setup({lfoDepth:100});x.voice.start();eq(x.voice.source.stopped,x.voice.lfo.stopped);eq(x.voice.source.started,1)});
 return results;
}
for(const c of checks(createSynthVoice))test(c.name,()=>assert.ok(c.pass,c.error));

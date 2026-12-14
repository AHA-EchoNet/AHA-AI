import test from 'node:test';
import assert from 'node:assert/strict';
import {inspectBetaWav} from './music-beta-audio-qa.mjs';
function checks(inspect){
 const out=[],test=(name,fn)=>{try{fn();out.push({name,pass:true})}catch(e){out.push({name,pass:false,error:String(e)})}},ok=x=>{if(!x)throw Error('assertion failed')},eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error('values differ')};
 function wav(fn,rate=44100){const frames=rate*5,b=new Uint8Array(44+frames*4),v=new DataView(b.buffer);for(const [o,s] of [[0,'RIFF'],[8,'WAVE'],[12,'fmt '],[36,'data']])for(let i=0;i<s.length;i++)b[o+i]=s.charCodeAt(i);v.setUint32(4,b.length-8,true);v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,2,true);v.setUint32(24,rate,true);v.setUint32(28,rate*4,true);v.setUint16(32,4,true);v.setUint16(34,16,true);v.setUint32(40,b.length-44,true);for(let i=0;i<frames;i++){const [l,r]=fn(i,rate);v.setInt16(44+i*4,l,true);v.setInt16(46+i*4,r,true);}return b;}
 const run=b=>inspect(b,{bars:1,bpm:240});
 test('silence detected',()=>{const r=run(wav(()=>[0,0]));eq([r.peakDbfs,r.rmsDbfs,r.nonzeroFrames,r.stereoCorrelation],[null,null,0,null])});
 test('PCM amplitude and RMS',()=>{const r=run(wav(()=>[16384,16384]));eq([r.peakDbfs,r.rmsDbfs,r.stereoCorrelation],[-6.02,-6.02,1])});
 test('opposite stereo polarity',()=>eq(run(wav(()=>[8192,-8192])).stereoCorrelation,-1));
 test('saturation counted per sample',()=>eq(run(wav(i=>i===0?[-32768,32767]:[0,0])).saturatedSamples,2));
 test('arrangement excludes tail',()=>{const r=run(wav((i,rate)=>i<rate?[8192,8192]:[0,0]));eq(r.rmsDbfs,-12.04);ok(r.wholeFileRmsDbfs<r.rmsDbfs);eq(r.barRmsDbfs,[-12.04])});
 test('48 kHz accepted',()=>eq(run(wav(()=>[1,1],48000)).sampleRate,48000));
 test('bad header rejected',()=>{const b=wav(()=>[0,0]);b[0]=0;let denied=false;try{run(b)}catch{denied=true}ok(denied)});
 test('wrong duration rejected',()=>{let denied=false;try{inspect(wav(()=>[0,0]),{bars:2,bpm:240})}catch{denied=true}ok(denied)});
 return out;
}
for(const c of checks(inspectBetaWav))test(c.name,()=>assert.ok(c.pass,c.error));

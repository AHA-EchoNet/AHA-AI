import test from 'node:test';
import assert from 'node:assert/strict';
import {exportMusicMidi} from './music-midi-export.mjs';
function midiChecks(exporter){
 const results=[];const test=(name,f)=>{try{f();results.push({name,pass:true})}catch(e){results.push({name,pass:false,error:String(e)})}};
 const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(JSON.stringify([a,b]))};
 const studio={actions:{'music:studio':()=>({})},stepsFor:(t,b)=>t.variations?.[b]??t.steps};
 const state={bpm:120,swing:20,bars:2,tracks:[{instrument:'kick',gainDb:-12,pan:0,muted:false,steps:[1,1,...Array(14).fill(0)],variations:{2:[0,0,1,...Array(13).fill(0)]}},{instrument:'bass',gainDb:-12,pan:0,muted:false,notes:[{pitch:48,step:0,length:4,velocity:.75},{pitch:48,step:4,length:4,velocity:.75}]},{instrument:'pad',gainDb:-12,pan:0,muted:true,notes:[]}]};
 function parse(bytes){
  const read=(i,n)=>Array.from(bytes.slice(i,i+n)).reduce((a,b)=>a*256+b,0);
  const str=(i,n)=>String.fromCharCode(...bytes.slice(i,i+n));
  const tracks=[];let i=14;
  while(i<bytes.length){if(str(i,4)!=='MTrk')throw Error('invalid chunk');const len=read(i+4,4);i+=8;const end=i+len,events=[];let t=0;
   function vlq(){let n=0,b;do{if(i>=end)throw Error('truncated');b=bytes[i++];n=n*128+(b&127);}while(b&128);return n;}
   while(i<end){t+=vlq();const status=bytes[i++];if(status===255){const type=bytes[i++],length=vlq();events.push({t,status,type,data:Array.from(bytes.slice(i,i+length))});i+=length;}else{const length=(status&240)===192?1:2;events.push({t,status,data:Array.from(bytes.slice(i,i+length))});i+=length;}}
   if(i!==end)throw Error('chunk boundary');tracks.push(events);
  }return {header:str(0,4),format:read(8,2),count:read(10,2),ppq:read(12,2),tracks};
 }
 const file=()=>parse(exporter(studio,state));
 test('standard MIDI header',()=>{const r=file();eq([r.header,r.format,r.ppq],['MThd',1,480])});
 test('tempo track plus unmuted instruments',()=>{const r=file();eq(r.count,3);eq(r.tracks.length,3)});
 test('120 BPM encoded',()=>eq(file().tracks[0][0].data,[7,161,32]));
 test('4/4 meter',()=>eq(file().tracks[0][1].data,[4,2,24,8]));
 test('swing timing and per-bar variation',()=>eq(file().tracks[1].filter(e=>e.status===153).map(e=>e.t),[0,144,2160]));
 test('GM kick channel',()=>eq(file().tracks[1].filter(e=>e.status===153).map(e=>e.data[0]),[36,36,36]));
 test('melodic program',()=>eq(file().tracks[2][0].data,[38]));
 test('note off before next note on',()=>eq(file().tracks[2].filter(e=>e.t===480).map(e=>e.status),[128,144]));
 test('all tracks retain arrangement length',()=>eq(file().tracks.map(t=>t.at(-1).t),[3840,3840,3840]));
 test('output detached and deterministic',()=>eq(Array.from(exporter(studio,state)),Array.from(exporter(studio,state))));
 test('overlapping notes merged',()=>{const s=JSON.parse(JSON.stringify(state));s.tracks[1].notes[1].step=2;const r=parse(exporter(studio,s));eq(r.tracks[2].filter(e=>e.status===144).length,1);eq(r.tracks[2].filter(e=>e.status===128)[0].t,720)});
 return results;
}
for(const c of midiChecks(exportMusicMidi))test(c.name,()=>assert.ok(c.pass,c.error));

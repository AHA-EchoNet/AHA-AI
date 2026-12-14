import test from 'node:test';
import assert from 'node:assert/strict';
import {createMusicStudio} from './music-studio.mjs';
import {createMusicStudioRC2} from './music-studio-rc2.mjs';
import {createMusicStudioRC3} from './music-studio-rc3.mjs';
import {createMusicStudioRC4} from './music-studio-rc4.mjs';
import {createMusicStudioRC5} from './music-studio-rc5.mjs';
import {createMusicStudioRC7} from './music-studio-rc7.mjs';
import {createMusicStudioRC8} from './music-studio-rc8.mjs';
import {createMusicStudioRC11} from './music-studio-rc11.mjs';
import {createMusicStudioRC13} from './music-studio-rc13.mjs';
import {createMusicStudioRC15} from './music-studio-rc15.mjs';
import {createRenderPlan,createDrumVoice} from './music-wav-export.mjs';
import {exportMusicMidi} from './music-midi-export.mjs';
let base=createMusicStudio();
for(const extend of [createMusicStudioRC2,createMusicStudioRC3,createMusicStudioRC4,createMusicStudioRC5,createMusicStudioRC7,createMusicStudioRC8,createMusicStudioRC11,createMusicStudioRC13])base=extend(base,{maxBars:16});
const s=createMusicStudioRC15(base),a=s.actions['music:studio'];
let state=s.createProject();
for(const instrument of ['bass','pad','lead','keys'])state=a(state,{type:'add-instrument',instrument}).state;
state=a(state,{type:'add-percussion'}).state;
const p=(text,st=state)=>s.propose({text,snapshot:{state:st,revision:7}});
const run=(text,st=state)=>{const r=p(text,st);assert.equal(r.status,'proposal',r.message);return a(st,r.args).state;};
test('eight instrument families and 24 new presets',()=>{assert.equal(s.library().length,8);assert.equal(s.library().reduce((n,e)=>n+e.presets.length,0),24);});
for(const entry of s.library())for(const preset of entry.presets)test(entry.instrument+' / '+preset+' roundtrip',()=>{
 const before=JSON.stringify(state),r=a(state,{type:'library-preset',trackId:entry.instrument,preset}).state,t=r.tracks.find(t=>t.id===entry.instrument);
 const restored=s.deserialize(s.serialize(r)).tracks.find(t=>t.id===entry.instrument);
 if(entry.kind==='drum'){assert.equal(t.drumPreset,preset);assert.equal(restored.drumPreset,preset);assert.ok(s.drumPatch(t).decay>0);}
 else {assert.deepEqual(s.synth(restored),s.synth(t));assert.notDeepEqual(s.synth(t),s.synth(state.tracks.find(t=>t.id===entry.instrument)));}
 assert.equal(JSON.stringify(state),before);
});
test('selected snare preset updates only snare',()=>{const r=run('Bruk preset bred clap på skarptrommen');assert.equal(r.tracks.find(t=>t.id==='snare').drumPreset,'bred clap');assert.equal(r.tracks.find(t=>t.id==='kick').drumPreset,undefined);});
test('unknown preset rejected',()=>assert.equal(p('Bruk preset ukjent på bassen').status,'clarify'));
test('wrong instrument rejected',()=>assert.equal(p('Bruk preset subbass på skarptrommen').status,'clarify'));
test('duplicate percussion rejected',()=>assert.equal(p('Legg til perkusjon').status,'clarify'));
test('percussion bar edit',()=>{let r=run('Sett arrangementet til 16 takter');r=run('Veksle perkusjonen i takt 16 trinn 3',r);assert.equal(s.stepsFor(r.tracks.find(t=>t.id==='perc'),16)[2],1);assert.equal(s.stepsFor(r.tracks.find(t=>t.id==='perc'),1)[2],0);});
test('percussion automation',()=>assert.equal(run('Automatiser volum på perkusjonen i takt 1 til -12 dB').tracks.find(t=>t.id==='perc').automation.gain[0].value,-12));
test('percussion render plan includes events',()=>assert.equal(createRenderPlan(s,state).events.filter(e=>e.trackId==='perc').length,2));
test('percussion solo MIDI has one instrument',()=>assert.equal(new DataView(exportMusicMidi(s,run('Sett solo på perkusjonen på')).buffer).getUint16(10),2));
test('version 4 remains readable',()=>assert.equal(s.deserialize(base.serialize(base.createProject())).tracks.length,3));
test('invalid drum preset file rejected',()=>{const j=JSON.parse(s.serialize(state));j.state.tracks[0].drumPreset='invalid';assert.throws(()=>s.deserialize(JSON.stringify(j)));});
test('kick preset reaches oscillator frequency and decay',()=>{
 const calls=[],param={setValueAtTime:(v,t)=>calls.push(['set',v,t]),exponentialRampToValueAtTime:(v,t)=>calls.push(['ramp',v,t])};
 const osc={frequency:param,connect(){},start(){},stop(t){calls.push(['stop',t]);}},gain={gain:param,connect(){}};
 const r=run('Bruk preset dyp 808 på basstrommen'),t=r.tracks.find(t=>t.id==='kick');
 const voice=createDrumVoice({createGain:()=>gain,createOscillator:()=>osc},{...t,drumPatch:s.drumPatch(t)},1,{});voice.start();
 assert.deepEqual(calls[0],['set',90,1]);assert.ok(Math.abs(calls.at(-1)[1]-1.37)<.00001);
});

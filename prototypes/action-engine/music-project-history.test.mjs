import test from 'node:test';
import assert from 'node:assert/strict';
import {createProjectHistory,createLocalProjectStore,createNamedProjectLibrary} from './music-project-history.mjs';
function checks({createProjectHistory:history,createLocalProjectStore:recovery,createNamedProjectLibrary:library}){
 const results=[],test=(name,fn)=>{try{fn();results.push({name,pass:true})}catch(e){results.push({name,pass:false,error:String(e)})}},eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error('values differ')};
 const codec={serialize:JSON.stringify,deserialize:JSON.parse},state=n=>({bpm:n}),now=()=> '2026-12-14T05:00:00.000Z';
 const storage=()=>{const map=new Map();return {getItem:k=>map.get(k)??null,setItem:(k,v)=>map.set(k,v),removeItem:k=>map.delete(k)}};
 test('three consecutive undo steps',()=>{const h=history(codec);for(let i=1;i<=3;i++)h.record(state(i),state(i+1));let x=state(4);for(let i=3;i>=1;i--){x=h.undo(x);eq(x,state(i))}eq(h.undo(x),null)});
 test('redo restores chronological states',()=>{const h=history(codec);h.record(state(1),state(2));h.record(state(2),state(3));let x=h.undo(state(3));x=h.undo(x);eq(h.redo(x),state(2));eq(h.redo(state(2)),state(3));eq(h.redo(state(3)),null)});
 test('new edit invalidates redo',()=>{const h=history(codec);h.record(state(1),state(2));h.undo(state(2));h.record(state(1),state(3));eq(h.counts(),{undo:1,redo:0})});
 test('no-op does not add history',()=>{const h=history(codec);eq(h.record(state(1),state(1)),false);eq(h.counts(),{undo:0,redo:0})});
 test('entry count bounded',()=>{const h=history({...codec,maxEntries:2});for(let i=1;i<=5;i++)h.record(state(i),state(i+1));eq(h.counts().undo,2);eq(h.undo(state(6)),state(5));eq(h.undo(state(5)),state(4))});
 test('memory bounded',()=>{const h=history({...codec,maxChars:20});h.record(state(1),state(2));h.record(state(2),state(3));h.record(state(3),state(4));eq(h.counts().undo,2)});
 test('snapshot detached',()=>{const h=history(codec),s=state(1);h.record(s,state(2));s.bpm=8;eq(h.undo(state(2)),state(1))});
 test('clear history',()=>{const h=history(codec);h.record(state(1),state(2));h.clear();eq(h.counts(),{undo:0,redo:0})});
 test('recovery saved and opened by new instance',()=>{const s=storage(),a=recovery({...codec,storage:s,now});eq(a.save(state(120)).status,'saved');eq(recovery({...codec,storage:s}).read(),{status:'saved',savedAt:now(),state:state(120)})});
 test('recovery clear',()=>{const s=recovery({...codec,storage:storage(),now});s.save(state(120));eq(s.clear().status,'empty');eq(s.read().status,'empty')});
 test('storage unavailable handled',()=>{const s=recovery({...codec,storage:{getItem(){throw Error('blocked')},setItem(){throw Error('quota')},removeItem(){throw Error('blocked')}}});eq([s.read().status,s.save(state(120)).status,s.clear().status],['unavailable','unavailable','unavailable'])});
 test('malformed recovery not loaded',()=>{const s=storage();s.setItem('aha-studios-recovery-v1','bad');eq(recovery({...codec,storage:s}).read().status,'unavailable')});
 test('named library versions independent',()=>{const l=library({...codec,storage:storage(),now});l.save('A',state(100));l.save('B',state(120));eq(l.open('A').state,state(100));eq(l.open('B').state,state(120));eq(l.list().entries.map(e=>e.name),['A','B'])});
 test('duplicate version not overwritten',()=>{const l=library({...codec,storage:storage(),now});l.save('A',state(100));eq(l.save(' A ',state(130)).status,'exists');eq(l.open('A').state,state(100))});
 test('library count bounded',()=>{const l=library({...codec,storage:storage(),now});for(let i=0;i<5;i++)eq(l.save('v'+i,state(i)).status,'saved');eq(l.save('extra',state(8)).status,'unavailable');eq(l.list().entries.length,5)});
 test('remove version only',()=>{const l=library({...codec,storage:storage(),now});l.save('A',state(100));l.save('B',state(120));eq(l.remove('A').status,'removed');eq(l.open('A').status,'missing');eq(l.open('B').state,state(120))});
 test('invalid name rejected',()=>{const l=library({...codec,storage:storage(),now});eq(l.save('  ',state(100)).status,'unavailable')});
 test('quota failure never reports success',()=>{const l=library({...codec,storage:{getItem:()=>null,setItem(){throw Error('quota')}}});eq(l.save('A',state(100)).status,'unavailable')});
 return results;
}
for(const c of checks({createProjectHistory,createLocalProjectStore,createNamedProjectLibrary}))test(c.name,()=>assert.ok(c.pass,c.error));

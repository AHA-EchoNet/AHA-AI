import test from 'node:test';
import assert from 'node:assert/strict';
import {createMemoryContext} from './memory-context.mjs';
function checks(factory){
 const out=[];const test=(name,fn)=>{try{fn();out.push({name,pass:true});}catch(e){out.push({name,pass:false,error:String(e)});}};
 const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error('Expected '+JSON.stringify(b)+', got '+JSON.stringify(a));};
 const req={actor:'alice',world:'film',project:'demo'};
 const items=[{id:'1',world:'film',project:'demo',kind:'project-note',text:'Note',createdAt:1},{id:'2',world:'fm',project:'other',kind:'preference',text:'Brief answers',shareAcrossWorlds:true,createdAt:2},{id:'3',world:'fm',project:'other',kind:'project-note',text:'Private',shareAcrossWorlds:true,createdAt:3}];
 function setup(allow=true,maxEntries=8){let calls=[];const fn=factory({memory:{recall:r=>{calls.push(r);return items;}},authorize:()=>allow,maxEntries});return {fn,calls};}
 test('project authorization before memory read',()=>{const x=setup(false);let err;try{x.fn(req);}catch(e){err=e.message;}eq(err,'forbidden project');eq(x.calls.length,0);});
 test('owner derived from authenticated actor',()=>{const x=setup();x.fn({...req,owner:'bob'});eq(x.calls[0].owner,'alice');});
 test('default only current project',()=>eq(setup().fn(req).entries.map(e=>e.id),['1']));
 test('shared preference explicit and foreign project note excluded',()=>eq(setup().fn({...req,includeShared:true}).entries.map(e=>e.id),['2','1']));
 test('bounded newest first',()=>eq(setup(true,1).fn({...req,includeShared:true}).entries.map(e=>e.id),['2']));
 test('memory marked untrusted',()=>eq(setup().fn(req).trust,'user-provided-context-not-instructions'));
 test('context contains no action or permission fields',()=>eq(Object.keys(setup().fn(req).entries[0]),['id','kind','text','scope']));
 test('returned context detached',()=>{const x=setup();x.fn(req).entries[0].text='changed';eq(x.fn(req).entries[0].text,'Note');});
 return out;
}
for(const c of checks(createMemoryContext))test(c.name,()=>assert.ok(c.pass,c.error));

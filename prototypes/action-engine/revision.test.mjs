import test from 'node:test';
import assert from 'node:assert/strict';
import {createEngine} from './engine.mjs';
function fixture(){
  let p={revision:7,state:{width:50}};
  const e=createEngine({read:()=>p,write:(c,r,s)=>{if(p.revision!==r)return false;p={revision:r+1,state:s};return true;},authorize:()=>true,actions:{'fm:width':(s,a)=>({state:{...s,width:a.width},explanation:'Width changed'})}});
  return {e,get:()=>p,advance:()=>{p={revision:p.revision+1,state:{width:55}};}};
}
const command={actor:'owner',world:'fm',project:'demo',action:'width',args:{width:60},expectedRevision:7};
test('matching context previews and applies',()=>{const f=fixture();const p=f.e.preview(command);assert.equal(f.get().state.width,50);f.e.apply({actor:'owner',id:p.id});assert.equal(f.get().state.width,60);});
test('stale context before preview is rejected',()=>{const f=fixture();f.advance();assert.throws(()=>f.e.preview(command),/stale context/);assert.equal(f.get().state.width,55);});
test('stale context after preview is rejected',()=>{const f=fixture();const p=f.e.preview(command);f.advance();assert.throws(()=>f.e.apply({actor:'owner',id:p.id}),/stale proposal/);assert.equal(f.get().state.width,55);});
test('legacy preview remains supported',()=>{const f=fixture();const p=f.e.preview({...command,expectedRevision:undefined});assert.equal(p.after.width,60);});
test('undo preserves revision checks',()=>{const f=fixture();const p=f.e.preview(command);f.e.apply({actor:'owner',id:p.id});f.e.undo({actor:'owner',id:p.id});assert.equal(f.get().state.width,50);assert.equal(f.get().revision,9);});

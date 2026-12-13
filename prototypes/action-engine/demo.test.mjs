import test from 'node:test';
import assert from 'node:assert/strict';
import { createEngine } from './engine.mjs';
function fixture() {
  let allowed = true;
  const projects = {film:{revision:0,state:{musicDb:-6}},fm:{revision:0,state:{width:50}}};
  const e = createEngine({read: c=>projects[c.world], write:(c,r,s)=>{
    if(projects[c.world].revision!==r)return false;
    projects[c.world]={revision:r+1,state:s};return true;
  },authorize:(actor,key,c)=>allowed&&actor==='owner'&&c.project==='demo',actions:{
    'film:music':(s,a)=>{if(!Number.isFinite(a.db)||a.db>0||a.db< -60)throw Error('invalid dB');return {state:{...s,musicDb:a.db},explanation:'Musikkvolum endret'};},
    'fm:width':(s,a)=>{if(!Number.isInteger(a.width)||a.width<0||a.width>100)throw Error('invalid width');return {state:{...s,width:a.width},explanation:'Angrepsbredde endret'};}
  }});
  return {e,projects,revoke:()=>{allowed=false;}};
}
const film={actor:'owner',world:'film',project:'demo',action:'music',args:{db:-12}};
test('preview does not mutate state',()=>{const {e,projects}=fixture();const p=e.preview(film);assert.equal(projects.film.state.musicDb,-6);assert.equal(p.after.musicDb,-12);});
test('apply changes only intended world',()=>{const {e,projects}=fixture();e.apply({actor:'owner',id:e.preview(film).id});assert.equal(projects.film.state.musicDb,-12);assert.equal(projects.fm.state.width,50);});
test('unknown action rejected',()=>{const {e}=fixture();assert.throws(()=>e.preview({...film,action:'delete'}),/unknown/);});
test('invalid parameters rejected',()=>{const {e}=fixture();assert.throws(()=>e.preview({...film,args:{db:5}}),/invalid/);});
test('unauthorized actor rejected',()=>{const {e}=fixture();assert.throws(()=>e.preview({...film,actor:'other'}),/forbidden/);});
test('another actor cannot apply proposal',()=>{const {e}=fixture();assert.throws(()=>e.apply({actor:'other',id:e.preview(film).id}),/invalid proposal/);});
test('revoked permission checked again',()=>{const {e,revoke}=fixture();const p=e.preview(film);revoke();assert.throws(()=>e.apply({actor:'owner',id:p.id}),/forbidden/);});
test('stale proposal rejected',()=>{const {e}=fixture();const a=e.preview(film),b=e.preview(film);e.apply({actor:'owner',id:a.id});assert.throws(()=>e.apply({actor:'owner',id:b.id}),/stale/);});
test('proposal cannot be applied twice',()=>{const {e}=fixture();const p=e.preview(film);e.apply({actor:'owner',id:p.id});assert.throws(()=>e.apply({actor:'owner',id:p.id}),/invalid proposal/);});
test('preview output cannot tamper with pending proposal',()=>{const {e,projects}=fixture();const p=e.preview(film);p.after.musicDb=0;e.apply({actor:'owner',id:p.id});assert.equal(projects.film.state.musicDb,-12);});
test('FM action supported without changing film',()=>{const {e,projects}=fixture();const p=e.preview({actor:'owner',world:'fm',project:'demo',action:'width',args:{width:75}});e.apply({actor:'owner',id:p.id});assert.equal(projects.fm.state.width,75);assert.equal(projects.film.state.musicDb,-6);});
test('undo restores original state',()=>{const {e,projects}=fixture();const p=e.preview(film);e.apply({actor:'owner',id:p.id});e.undo({actor:'owner',id:p.id});assert.equal(projects.film.state.musicDb,-6);});
test('undo cannot overwrite newer changes',()=>{const {e}=fixture();const a=e.preview(film);e.apply({actor:'owner',id:a.id});const b=e.preview({...film,args:{db:-20}});e.apply({actor:'owner',id:b.id});assert.throws(()=>e.undo({actor:'owner',id:a.id}),/stale/);});
test('undo checks ownership',()=>{const {e}=fixture();const p=e.preview(film);e.apply({actor:'owner',id:p.id});assert.throws(()=>e.undo({actor:'other',id:p.id}),/invalid receipt/);});

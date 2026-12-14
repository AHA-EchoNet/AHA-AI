import test from 'node:test';
import assert from 'node:assert/strict';
import {createGuide} from './guide.mjs';
import {createEngine} from './engine.mjs';
function fixture(){
  let reads=0;
  const data={film:{revision:0,state:{musicDb:-4,dialoguePresent:true}},fm:{revision:0,state:{width:50,possession:68,xG:0.3,minute:60}}};
  const read=c=>{reads++;return data[c.world];};
  const authorize=(actor,key,c)=>actor==='owner'&&c.project==='demo';
  const guide=createGuide({read,authorize});
  return {guide,data,read,authorize,reads:()=>reads};
}
const req={actor:'owner',world:'film',project:'demo',requested:true};
test('film dialogue suggestion has evidence',()=>{const {guide}=fixture();const [a]=guide(req);assert.equal(a.topic,'dialogue');assert.equal(a.evidence.musicDb,-4);assert.equal(a.confidence,'heuristic');});
test('FM suggestion uses observable statistics',()=>{const {guide}=fixture();const [a]=guide({...req,world:'fm'});assert.equal(a.action.args.width,75);assert.equal(a.evidence.xG,0.3);});
test('off never reads project',()=>{const f=fixture();assert.deepEqual(f.guide({...req,mode:'off'}),[]);assert.equal(f.reads(),0);});
test('on-demand is silent unless asked',()=>{const f=fixture();assert.deepEqual(f.guide({...req,requested:false}),[]);assert.equal(f.reads(),0);});
test('proactive can advise without request',()=>{const f=fixture();assert.equal(f.guide({...req,requested:false,mode:'proactive'}).length,1);});
test('unauthorized requests never read',()=>{const f=fixture();assert.throws(()=>f.guide({...req,actor:'other'}),/forbidden/);assert.equal(f.reads(),0);});
test('project access isolated',()=>{const f=fixture();assert.throws(()=>f.guide({...req,project:'other'}),/forbidden/);assert.equal(f.reads(),0);});
test('no advice without sufficient film evidence',()=>{const f=fixture();f.data.film.state.dialoguePresent=false;assert.deepEqual(f.guide(req),[]);});
test('no tactical advice without sufficient match time',()=>{const f=fixture();f.data.fm.state.minute=10;assert.deepEqual(f.guide({...req,world:'fm'}),[]);});
test('guide is read only and supplies revision',()=>{const f=fixture();const before=structuredClone(f.data);const [a]=f.guide(req);assert.equal(a.revision,0);a.evidence.musicDb=0;assert.deepEqual(f.data,before);});
test('unknown worlds rejected',()=>{const f=fixture();assert.throws(()=>f.guide({...req,world:'unknown'}),/unknown/);assert.equal(f.reads(),0);});
test('suggestion can become an explicit action preview',()=>{const f=fixture();const [a]=f.guide(req);const e=createEngine({read:f.read,authorize:f.authorize,write:(c,r,s)=>{if(f.data[c.world].revision!==r)return false;f.data[c.world]={revision:r+1,state:s};return true;},actions:{'film:music':(s,args)=>({state:{...s,musicDb:args.db},explanation:'Lower music'})}});const p=e.preview({actor:req.actor,...a.context,...a.action});assert.equal(f.data.film.state.musicDb,-4);e.apply({actor:req.actor,id:p.id});assert.equal(f.data.film.state.musicDb,-12);});

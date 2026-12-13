import test from 'node:test';
import assert from 'node:assert/strict';
import {createLightingAssistant} from './film-lighting.mjs';
const looks=[
  {
    "id": "original"
  },
  {
    "id": "warm"
  },
  {
    "id": "cool"
  },
  {
    "id": "noir"
  },
  {
    "id": "soft"
  }
];
function checks(factory,looks){
 const out=[];const test=(name,fn)=>{try{fn();out.push({name,pass:true});}catch(e){out.push({name,pass:false,error:String(e)});}};
 const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(`expected ${JSON.stringify(b)}, got ${JSON.stringify(a)}`);};
 const throws=(f,msg)=>{try{f();}catch(e){if(e.message===msg)return;throw e;}throw Error('expected '+msg);};
 const copy=x=>JSON.parse(JSON.stringify(x));
 const line={role:'A',text:'Jeg trodde ikke du kom.',duration:4,camera:'A',direction:'guarded',gestureA:'nervous',cameraSetup:{mode:'push',lens:50,distance:1.4,look:'original',exposure:0,keyPower:.75,fillPower:.55,bounce:.1,softness:.5,aperture:.2,focusOffset:.1}};
 const scene={version:1,environment:2,light:1,lines:[line,copy(line),copy(line)]};
 const state={scene,other:1},a=factory({looks,copy}),apply=a.actions['film:lighting-shots'],req={scene,index:0,revision:8};
 test('five real looks',()=>eq(looks.map(l=>l.id),['original','warm','cool','noir','soft']));
 for(const [text,field,value] of [['bruk varmt fargeuttrykk','look','warm'],['bruk kaldt fargeuttrykk','look','cool'],['bruk sort-hvitt','look','noir'],['bruk mykt fargeuttrykk','look','soft'],['gjør lyset mykere','softness',1],['gjør lyset hardere','softness',.2],['fjern utfyllingslyset','fillPower',0],['øk det reflekterte lyset','bounce',.25],['gjør bildet mørkere','exposure',-.25],['gjør bildet lysere','exposure',.25],['øk hovedlyset','keyPower',.9],['demp utfyllingslyset','fillPower',.4],['øk utfyllingslyset','fillPower',.7000000000000001],['sett hovedlyset til 60 prosent','keyPower',.6],['sett utfyllingslyset til 25 prosent','fillPower',.25],['sett reflektert lys til 20 prosent','bounce',.2],['sett mykheten til 90 prosent','softness',.9],['sett eksponeringen til -0,5','exposure',-.5]])test(text,()=>{const p=a.propose({...req,text});eq(p.status,'proposal');const actual=p.args.edits[0].patch[field];if(typeof value==='number'){if(!Number.isFinite(actual)||Math.abs(actual-value)>1e-9)throw Error('unexpected numeric value');}else eq(actual,value);eq(p.expectedRevision,8);});
 test('compound supported without claim of preserving face brightness',()=>{const p=a.propose({...req,text:'gjør bildet mørkere men behold hovedlyset'});eq(p.args.edits[0].patch,{exposure:-.25,keyPower:.75});eq(p.changes.length,1);});
 test('original already selected',()=>eq(a.propose({...req,text:'bruk originalt fargeuttrykk'}).status,'no-change'));
 test('out of bounds percentage',()=>eq(a.propose({...req,text:'sett hovedlyset til 110 prosent'}).status,'clarify'));
 test('minimum key power enforced',()=>eq(a.propose({...req,text:'sett hovedlyset til 0 prosent'}).status,'clarify'));
 test('exposure range enforced',()=>eq(a.propose({...req,text:'sett eksponeringen til -2'}).status,'clarify'));
 test('negative instruction not executed',()=>eq(a.propose({...req,text:'ikke gjør bildet mørkere'}).status,'clarify'));
 test('unknown composite not executed',()=>eq(a.propose({...req,text:'gjør bildet mørkere og slett scenen'}).status,'clarify'));
 test('unsupported spatial lights clarified',()=>eq(a.propose({...req,text:'sett en lampe bak skuespilleren'}).status,'clarify'));
 test('invalid revision',()=>eq(a.propose({...req,revision:null,text:'gjør bildet mørkere'}).status,'clarify'));
 test('invalid shot',()=>eq(a.propose({...req,index:9,text:'gjør bildet mørkere'}).status,'clarify'));
 test('single shot preserves all other fields',()=>{const r=apply(state,{edits:[{index:0,patch:{look:'noir',exposure:-.25}}]});eq(r.state.scene.lines[0],{...line,cameraSetup:{...line.cameraSetup,look:'noir',exposure:-.25}});eq(r.state.scene.lines.slice(1),scene.lines.slice(1));eq(r.state.scene.light,1);eq(state.scene.lines[0],line);});
 test('three shot batch',()=>{const r=apply(state,{edits:[{index:0,patch:{fillPower:0}},{index:1,patch:{look:'cool'}},{index:2,patch:{softness:1}}]});eq(r.state.scene.lines.map(l=>[l.cameraSetup.fillPower,l.cameraSetup.look,l.cameraSetup.softness]),[[0,'original',.5],[.55,'cool',.5],[.55,'original',1]]);});
 test('invalid final edit blocks all',()=>{const before=copy(state);throws(()=>apply(state,{edits:[{index:0,patch:{fillPower:0}},{index:2,patch:{exposure:99}}]}),'out of range');eq(state,before);});
 test('duplicate shot blocked',()=>throws(()=>apply(state,{edits:[{index:0,patch:{look:'cool'}},{index:0,patch:{fillPower:0}}]}),'duplicate shot'));
 test('camera lens blocked',()=>throws(()=>apply(state,{edits:[{index:0,patch:{lens:85}}]}),'unsupported lighting field'));
 test('focus blocked',()=>throws(()=>apply(state,{edits:[{index:0,patch:{focusOffset:0}}]}),'unsupported lighting field'));
 test('unknown look blocked',()=>throws(()=>apply(state,{edits:[{index:0,patch:{look:'invented'}}]}),'unknown look'));
 test('nonfinite values blocked',()=>throws(()=>apply(state,{edits:[{index:0,patch:{bounce:NaN}}]}),'out of range'));
 test('missing normalized field rejected',()=>eq(a.preview({scene:{lines:[{cameraSetup:{}}]},edits:[{index:0,patch:{exposure:.2}}],revision:8}).status,'clarify'));
 test('no change rejected',()=>throws(()=>apply(state,{edits:[{index:0,patch:{look:'original'}}]}),'no change'));
 test('preview independent of input',()=>{const edits=[{index:0,patch:{look:'cool'}}];const p=a.preview({scene,edits,revision:8});edits[0].patch.look='noir';eq(p.args.edits[0].patch.look,'cool');});
 return out;
}
for(const c of checks(createLightingAssistant,looks))test(c.name,()=>assert.ok(c.pass,c.error));

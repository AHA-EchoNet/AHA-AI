import test from 'node:test';
import assert from 'node:assert/strict';
import {createCameraAssistant} from './film-camera.mjs';
const catalog={
  "modes": [
    {
      "id": "follow"
    },
    {
      "id": "locked"
    },
    {
      "id": "pan"
    },
    {
      "id": "push"
    },
    {
      "id": "pull"
    },
    {
      "id": "truck"
    },
    {
      "id": "arc"
    },
    {
      "id": "manual"
    }
  ],
  "lenses": [
    24,
    28,
    35,
    50,
    70,
    85
  ]
};
function checks(factory,catalog){
 const out=[];const test=(name,fn)=>{try{fn();out.push({name,pass:true});}catch(e){out.push({name,pass:false,error:String(e)});}};
 const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(`expected ${JSON.stringify(b)}, got ${JSON.stringify(a)}`);};
 const throws=(f,msg)=>{try{f();}catch(e){if(e.message===msg)return;throw e;}throw Error('expected '+msg);};
 const copy=x=>JSON.parse(JSON.stringify(x));
 const line={role:'A',text:'Jeg trodde ikke du kom.',duration:4,camera:'wide',direction:'guarded',gestureA:'nervous',cameraSetup:{mode:'follow',lens:28,distance:3.9,angle:0,height:0,amount:.6,x:0,y:1.5,z:3,look:'warm',exposure:.2,keyPower:.75,fillPower:.55}};
 const scene={version:1,light:2,lines:[line,{...copy(line),role:'B',text:'Jeg måtte snakke med deg.'},{...copy(line),text:'Hva har skjedd?'}]};
 const state={scene,other:1},a=factory({...catalog,copy}),apply=a.actions['film:camera-shots'],req={scene,index:0,revision:8};
 test('eight real modes',()=>eq(catalog.modes.length,8));
 test('six real lenses',()=>eq(catalog.lenses,[24,28,35,50,70,85]));
 for(const [text,field,value] of [['lås kameraet','mode','locked'],['bruk panorering','mode','pan'],['kjør inn','mode','push'],['kjør ut','mode','pull'],['bruk sidekjøring','mode','truck'],['bruk buekjøring','mode','arc'],['kjør forsiktig inn','amount',.25],['kjør forsiktig ut','amount',.25],['bruk nærbilde av b','camera','B'],['følg skuespiller a','camera','A'],['bruk 85 mm objektiv','lens',85],['sett kameravinkelen til -20 grader','angle',-20],['sett kameraavstanden til 1,5 meter','distance',1.5],['hev kameraet','height',.1],['senk kameraet','height',-.1]])test(text,()=>{const p=a.propose({...req,text});eq(p.status,'proposal');eq(p.args.edits[0].patch[field],value);eq(p.expectedRevision,8);});
 test('total preset',()=>eq(a.propose({...req,text:'bruk totalbilde'}).args.edits[0].patch,{camera:'wide',lens:28,distance:3.9,mode:'locked'}));
 test('no change',()=>eq(a.propose({...req,text:'følg motivet'}).status,'no-change'));
 test('unsupported lens clarified',()=>eq(a.propose({...req,text:'bruk 100 mm'}).status,'clarify'));
 test('angle range enforced',()=>eq(a.propose({...req,text:'sett kameravinkelen til 50 grader'}).status,'clarify'));
 test('negative instruction clarified',()=>eq(a.propose({...req,text:'ikke kjør inn'}).status,'clarify'));
 test('combined unknown command clarified',()=>eq(a.propose({...req,text:'kjør inn og slett scenen'}).status,'clarify'));
 test('invalid shot clarified',()=>eq(a.propose({...req,index:8,text:'kjør inn'}).status,'clarify'));
 test('invalid revision clarified',()=>eq(a.propose({...req,revision:null,text:'kjør inn'}).status,'clarify'));
 test('single edit preserves dialogue light and other shots',()=>{const p=a.propose({...req,text:'bruk nærbilde av b'});const r=apply(state,p.args);eq(r.state.scene.lines[0],{...line,camera:'B',cameraSetup:{...line.cameraSetup,mode:'locked',lens:70,distance:1.4}});eq(r.state.scene.lines.slice(1),scene.lines.slice(1));eq(r.state.scene.light,2);eq(state.scene.lines[0],line);});
 test('three shot sequence atomic',()=>{const edits=[{index:0,patch:{mode:'locked'}},{index:1,patch:{camera:'B',mode:'push',amount:.25}},{index:2,patch:{camera:'A',lens:70,distance:1.4}}];const p=a.preview({scene,edits,revision:8});eq(p.status,'proposal');const r=apply(state,p.args);eq(r.state.scene.lines.map(x=>x.camera),['wide','B','A']);eq(r.state.scene.lines[1].cameraSetup.mode,'push');});
 test('invalid last shot prevents all edits',()=>{const before=copy(state);throws(()=>apply(state,{edits:[{index:0,patch:{mode:'locked'}},{index:2,patch:{lens:999}}]}),'invalid lens');eq(state,before);});
 test('duplicate shot blocked',()=>throws(()=>apply(state,{edits:[{index:0,patch:{lens:35}},{index:0,patch:{mode:'locked'}}]}),'duplicate shot'));
 test('non-camera field blocked',()=>throws(()=>apply(state,{edits:[{index:0,patch:{exposure:1}}]}),'unsupported camera field'));
 test('unknown subject blocked',()=>throws(()=>apply(state,{edits:[{index:0,patch:{camera:'C'}}]}),'invalid subject'));
 test('manual coordinates bounded',()=>throws(()=>apply(state,{edits:[{index:0,patch:{mode:'manual',x:2}}]}),'out of range'));
 test('manual placement typed supported',()=>eq(apply(state,{edits:[{index:0,patch:{mode:'manual',x:.4,y:1.7,z:2}}]}).state.scene.lines[0].cameraSetup.mode,'manual'));
 test('nonfinite values blocked',()=>throws(()=>apply(state,{edits:[{index:0,patch:{amount:NaN}}]}),'out of range'));
 test('non-normalized camera rejected',()=>eq(a.preview({scene:{...scene,lines:[{...line,cameraSetup:{}}]},edits:[{index:0,patch:{mode:'locked'}}],revision:8}).status,'clarify'));
 test('empty changes blocked',()=>throws(()=>apply(state,{edits:[{index:0,patch:{lens:28}}]}),'no change'));
 test('proposal independent from original edits',()=>{const edits=[{index:0,patch:{lens:35}}];const p=a.preview({scene,edits,revision:8});edits[0].patch.lens=85;eq(p.args.edits[0].patch.lens,35);});
 return out;
}
for(const c of checks(createCameraAssistant,catalog))test(c.name,()=>assert.ok(c.pass,c.error));

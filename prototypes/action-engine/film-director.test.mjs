import test from 'node:test';
import assert from 'node:assert/strict';
import {createDirectorAssistant} from './film-director.mjs';
// IDs extracted from FilmWork RC PR 1103, e8ce0e1f.
const catalog={
  "directions": [
    {
      "id": "neutral"
    },
    {
      "id": "guarded"
    },
    {
      "id": "curious"
    },
    {
      "id": "uneasy"
    },
    {
      "id": "resolved"
    }
  ],
  "gestures": [
    {
      "id": "none"
    },
    {
      "id": "emphasis"
    },
    {
      "id": "guarded"
    },
    {
      "id": "nervous"
    },
    {
      "id": "anger"
    },
    {
      "id": "uncertain"
    },
    {
      "id": "listen"
    },
    {
      "id": "calm"
    }
  ],
  "motions": [
    {
      "id": "hold"
    },
    {
      "id": "walk"
    },
    {
      "id": "run"
    },
    {
      "id": "wave"
    }
  ],
  "blocking": [
    {
      "id": "dialogue"
    },
    {
      "id": "confrontation"
    },
    {
      "id": "distance"
    }
  ]
};
function checks(factory,catalog){
 const out=[];const test=(name,f)=>{try{f();out.push({name,pass:true});}catch(e){out.push({name,pass:false,error:String(e)});}};
 const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(`expected ${JSON.stringify(b)}, got ${JSON.stringify(a)}`);};
 const throws=(f,msg)=>{try{f();}catch(e){if(e.message===msg)return;throw e;}throw Error('expected '+msg);};
 const copy=x=>JSON.parse(JSON.stringify(x));
 const scene={version:1,title:'Møtet',blocking:'dialogue',A:{direction:'neutral'},B:{direction:'curious'},lines:[{role:'A',text:'Jeg trodde ikke du kom.',direction:'inherit',duration:4,gestureA:'none',gestureB:'listen',gestureIntensity:.7,motion:'hold',camera:'wide',targetX:-.65,targetZ:0},{role:'B',text:'Jeg måtte snakke med deg.',direction:'inherit',duration:4,gestureA:'none',gestureB:'none',gestureIntensity:.7,motion:'walk',camera:'B',targetX:.65,targetZ:-.65}]};
 const state={scene,other:'preserved'},a=factory({...catalog,copy}),apply=a.actions['film:director-cue'],req={scene,index:0,role:'A',revision:9};
 test('actual direction catalog',()=>eq(catalog.directions.length,5));
 test('actual gesture catalog',()=>eq(catalog.gestures.length,8));
 test('actual motion catalog',()=>eq(catalog.motions.length,4));
 test('actual blocking catalog',()=>eq(catalog.blocking.length,3));
 for(const [text,field,value] of [['spill mer tilbakeholdent','direction','guarded'],['spill mer urolig','direction','uneasy'],['spill mer nysgjerrig','direction','curious'],['spill mer besluttsomt','direction','resolved'],['spill nøytralt','direction','neutral'],['vis nervøsitet','gesture','nervous'],['vis sinne','gesture','anger'],['vis usikkerhet','gesture','uncertain'],['lytt aktivt','gesture','listen'],['vær rolig og åpen','gesture','calm'],['vink','motion','wave'],['skap avstand mellom skuespillerne','blocking','distance'],['la skuespillerne stå i konfrontasjon','blocking','confrontation']])test(text,()=>{const p=a.propose({...req,text});eq(p.args,{index:0,role:'A',field,value});eq(p.expectedRevision,9);});
 test('no-op handled',()=>eq(a.propose({...req,text:'stå stille'}).status,'no-change'));
 test('unsupported gaze clarified',()=>eq(a.propose({...req,text:'se ned'}).status,'clarify'));
 test('compound instruction clarified',()=>eq(a.propose({...req,text:'vis sinne og slett scenen'}).status,'clarify'));
 test('negative instruction clarified',()=>eq(a.propose({...req,text:'ikke vis sinne'}).status,'clarify'));
 test('invalid revision clarified',()=>eq(a.propose({...req,revision:null,text:'vis sinne'}).status,'clarify'));
 test('direction only active actor',()=>eq(a.propose({...req,role:'B',text:'spill mer urolig'}).status,'clarify'));
 test('listener gesture supported',()=>eq(a.propose({...req,role:'B',text:'vis nervøsitet'}).args.role,'B'));
 test('invalid shot clarified',()=>eq(a.propose({...req,index:9,text:'vis sinne'}).status,'clarify'));
 test('shot edit preserves dialogue and other shot',()=>{const r=apply(state,{index:0,role:'A',field:'direction',value:'guarded'});eq(r.state.scene.lines[0],{...scene.lines[0],direction:'guarded'});eq(r.state.scene.lines[1],scene.lines[1]);eq(state.scene.lines[0].direction,'inherit');eq(r.state.other,'preserved');});
 test('listener edit preserves active gesture',()=>{const r=apply(state,{index:0,role:'B',field:'gesture',value:'nervous'});eq(r.state.scene.lines[0].gestureA,'none');eq(r.state.scene.lines[0].gestureB,'nervous');});
 test('global blocking explicitly scoped',()=>{const p=a.propose({...req,text:'skap avstand mellom skuespillerne'});eq(p.scope,'scene');const r=apply(state,p.args);eq(r.state.scene.blocking,'distance');eq(r.state.scene.lines,scene.lines);});
 test('moving gesture caveat',()=>{const p=a.propose({...req,index:1,role:'B',text:'vis sinne'});eq(Boolean(p.caveat),true);});
 test('motion caveat',()=>eq(Boolean(a.propose({...req,text:'vink'}).caveat),true));
 test('motion without target blocked',()=>throws(()=>apply(state,{index:0,role:'A',field:'motion',value:'walk'}),'movement target required'));
 test('unknown gesture blocked',()=>throws(()=>apply(state,{index:0,role:'A',field:'gesture',value:'invented'}),'unsupported gesture'));
 test('unknown field blocked',()=>throws(()=>apply(state,{index:0,role:'A',field:'text',value:'changed'}),'unsupported field'));
 test('no-op action rejected',()=>throws(()=>apply(state,{index:0,role:'A',field:'motion',value:'hold'}),'no change'));
 return out;
}
for(const c of checks(createDirectorAssistant,catalog))test(c.name,()=>assert.ok(c.pass,c.error));

import test from 'node:test';
import assert from 'node:assert/strict';
import {createFmAdvisor} from './fm-advisor.mjs';
function checks(factory){
 const outcomes=[];const test=(name,fn)=>{try{fn();outcomes.push({name,pass:true});}catch(e){outcomes.push({name,pass:false,error:String(e)});}};
 const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error('Expected '+JSON.stringify(b)+', got '+JSON.stringify(a));};
 const throws=(f,msg)=>{try{f();}catch(e){if(e.message===msg)return;throw e;}throw Error('Expected '+msg);};
 const req={actor:'alice',project:'save-1',mode:'league',topic:'tactics'};
 const fixture=()=>{
  let calls=[],allowed=true;
  const state={project:'save-1',mode:'league',revision:7,tactics:{plans:[{id:'current'},{id:'wide',name:'Wide'},{id:'direct'}],currentPlan:{id:'current'},opponent:{id:'op'},tacticalProfile:{widthScore:50},gameState:'level'},medical:{conditions:[{playerId:'p1',load:76,injury:{weeksOut:2}}]},match:{lastMatch:{id:'match-1'},report:{scoreLine:'2–1'}}};
  const deps={authorize:()=>allowed,read:c=>{calls.push(['read',c]);return state;},clone:x=>JSON.parse(JSON.stringify(x)),rankPlans:(plans,ctx)=>{calls.push(['rank',ctx]);return [{plan:plans[0],isCurrent:true},{plan:plans[1],matchupEdge:2,fitsGameState:true},{plan:{id:'fake'},matchupEdge:99},{plan:plans[2],matchupEdge:1,fitsGameState:true}];},rehabPath:m=>{calls.push(['rehab',m]);return {playerId:'p1',currentStage:{id:'individual_rehab'},known:['76/100'],missing:['No clinical results']};},availability:(p,id)=>({decisionId:id,status:id==='out'?'supported':'premature'}),postMatch:m=>{calls.push(['post',m]);return {scoreLine:'2–1',xgLine:'1.86–0.94',learningPoints:['Sikre restforsvaret']};}};
  return {state,calls,deps,run:factory(deps),deny:()=>{allowed=false;}};
 };
 test('authorization precedes read',()=>{const f=fixture();f.deny();throws(()=>f.run(req),'forbidden');eq(f.calls,[]);});
 test('reject unknown mode',()=>throws(()=>fixture().run({...req,mode:'training'}),'invalid request'));
 test('reject mismatched save',()=>throws(()=>fixture().run({...req,project:'other'}),'invalid snapshot'));
 test('reject mismatched mode',()=>throws(()=>fixture().run({...req,mode:'national'}),'invalid snapshot'));
 test('missing tactics not invented',()=>{const f=fixture();delete f.state.tactics;eq(f.run(req).status,'insufficient-data');});
 test('engine ordering retained and current excluded',()=>eq(fixture().run(req).candidates.map(x=>x.planId),['wide','direct']));
 test('invented plans excluded',()=>eq(fixture().run(req).candidates.some(x=>x.planId==='fake'),false));
 test('engine values not rescored',()=>eq(fixture().run(req).candidates[0].matchupEdge,2));
 test('revision and context returned',()=>{const a=fixture().run(req);eq(a.revision,7);eq(a.context.mode,'league');eq(a.readOnly,true);});
 test('tactics delegates exact opponent and profile',()=>{const f=fixture();f.run(req);eq(f.calls[1][1].tacticalProfile,{widthScore:50});eq(f.calls[1][1].opponent,{id:'op'});});
 test('state not mutated even by dependency',()=>{const f=fixture();const before=JSON.stringify(f.state);f.deps.rankPlans=p=>{p.pop();return [];};factory(f.deps)(req);eq(JSON.stringify(f.state),before);});
 test('rehab keeps engine statuses',()=>{const r=fixture().run({...req,topic:'rehabilitation'});eq(r.choices.map(x=>x.status),['supported','premature','premature']);eq(r.playerId,'p1');});
 test('no invented rehabilitation path',()=>{const f=fixture();f.deps.rehabPath=()=>null;eq(factory(f.deps)({...req,topic:'rehabilitation'}).status,'no-active-path');});
 test('missing conditions reported',()=>{const f=fixture();delete f.state.medical;eq(f.run({...req,topic:'rehabilitation'}).status,'insufficient-data');});
 test('post match uses existing xG and score',()=>{const r=fixture().run({...req,topic:'post-match'});eq(r.scoreLine,'2–1');eq(r.xgLine,'1.86–0.94');eq(r.matchId,'match-1');});
 test('missing report does not fabricate',()=>{const f=fixture();delete f.state.match.report;eq(f.run({...req,topic:'post-match'}).status,'insufficient-data');});
 test('no write or action exposed',()=>{const a=fixture().run(req);eq(Object.hasOwn(a,'action'),false);eq(a.readOnly,true);});
 test('invalid topic rejected',()=>throws(()=>fixture().run({...req,topic:'transfer'}),'invalid request'));
 return outcomes;
}
for(const c of checks(createFmAdvisor))test(c.name,()=>assert.ok(c.pass,c.error));

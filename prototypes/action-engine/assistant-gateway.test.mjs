import test from 'node:test';
import assert from 'node:assert/strict';
import {createAssistantGateway} from './assistant-gateway.mjs';
function gatewayChecks(factory){
 const out=[];const test=(name,fn)=>{try{fn();out.push({name,pass:true});}catch(e){out.push({name,pass:false,error:String(e)});}};
 const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error('Expected '+JSON.stringify(b)+', got '+JSON.stringify(a));};
 const throws=(fn,msg)=>{try{fn();}catch(e){if(e.message===msg)return;throw e;}throw Error('Expected '+msg);};
 const film={actor:'alice',world:'film',project:'p',text:'Demp musikken'};
 function fixture(){
  const calls=[];let allowed=true,n=0;
  const deps={authorize:()=>allowed,read:c=>{calls.push(['read',c]);return {...c,revision:4,state:{plan:{id:'x'}}};},engine:{preview:r=>{calls.push(['preview',r]);return {id:String(++n),before:{x:1},after:{x:2},explanation:'change'};},apply:r=>{calls.push(['apply',r]);return {applied:true};},undo:r=>{calls.push(['undo',r]);return {undone:true};}},language:({world,text})=>text==='Demp musikken'&&world==='film'?{status:'proposal',action:'music',args:{db:-12},expectedRevision:4}:{status:'clarify'},music:{propose:()=>({status:'proposal',action:'studio',args:{type:'tempo',bpm:130},expectedRevision:4})},film:{propose:()=>({status:'proposal',action:'post-decision',args:{decisionId:'x'},expectedRevision:4})},guide:r=>{calls.push(['guide',r]);return ['guide'];},fmAdvisor:r=>{calls.push(['fm',r]);return {topic:r.topic};},memoryContext:r=>{calls.push(['memory',r]);return {entries:[]};}};
  return {deps,calls,api:factory(deps),deny:()=>{allowed=false;}};
 }
 test('access checked before read',()=>{const f=fixture();f.deny();throws(()=>f.api.propose(film),'forbidden');eq(f.calls,[]);});
 test('unknown world denied',()=>throws(()=>fixture().api.propose({...film,world:'unknown'}),'invalid scope'));
 test('empty input does not read',()=>{const f=fixture();eq(f.api.propose({...film,text:''}).status,'clarify');eq(f.calls,[]);});
 test('film language route binds revision',()=>{const f=fixture();eq(f.api.propose(film).status,'preview');eq(f.calls[1][1].expectedRevision,4);eq(f.calls[1][1].action,'music');});
 test('film catalog fallback',()=>{const f=fixture();f.api.propose({...film,text:'bruk montasje'});eq(f.calls[1][1].action,'post-decision');});
 test('music route',()=>{const f=fixture();f.api.propose({...film,world:'music'});eq(f.calls[1][1].action,'studio');});
 test('FM unknown command does not route to film',()=>eq(fixture().api.propose({...film,world:'fm'}).status,'clarify'));
 test('cross-world proposal rejected',()=>{const f=fixture();f.deps.music.propose=()=>({status:'proposal',action:'width',args:{width:90},expectedRevision:4});throws(()=>factory(f.deps).propose({...film,world:'music'}),'invalid proposal');});
 test('stale interpreter revision rejected',()=>{const f=fixture();f.deps.language=()=>({status:'proposal',action:'music',expectedRevision:3});throws(()=>factory(f.deps).propose(film),'invalid proposal');});
 test('wrong snapshot project rejected',()=>{const f=fixture();f.deps.read=()=>({world:'film',project:'other',revision:4});eq(factory(f.deps).propose(film).status,'insufficient-data');});
 test('preview does not apply',()=>{const f=fixture();f.api.propose(film);eq(f.calls.map(c=>c[0]),['read','preview']);});
 test('confirmation must be explicit',()=>{const f=fixture();const p=f.api.propose(film);throws(()=>f.api.apply({...film,id:p.id,confirmed:'true'}),'confirmation required');});
 test('correct receipt applies once',()=>{const f=fixture();const p=f.api.propose(film);eq(f.api.apply({...film,id:p.id,confirmed:true}).applied,true);throws(()=>f.api.apply({...film,id:p.id,confirmed:true}),'invalid receipt');});
 test('wrong world receipt rejected',()=>{const f=fixture();const p=f.api.propose(film);throws(()=>f.api.apply({...film,world:'fm',id:p.id,confirmed:true}),'invalid receipt');});
 test('wrong project receipt rejected',()=>{const f=fixture();const p=f.api.propose(film);throws(()=>f.api.apply({...film,project:'other',id:p.id,confirmed:true}),'invalid receipt');});
 test('wrong actor receipt rejected',()=>{const f=fixture();const p=f.api.propose(film);throws(()=>f.api.apply({...film,actor:'bob',id:p.id,confirmed:true}),'invalid receipt');});
 test('revoked permission prevents apply',()=>{const f=fixture();const p=f.api.propose(film);f.deny();throws(()=>f.api.apply({...film,id:p.id,confirmed:true}),'forbidden');});
 test('undo only applied receipt',()=>{const f=fixture();const p=f.api.propose(film);throws(()=>f.api.undo({...film,id:p.id}),'invalid receipt');f.api.apply({...film,id:p.id,confirmed:true});eq(f.api.undo({...film,id:p.id}).undone,true);throws(()=>f.api.undo({...film,id:p.id}),'invalid receipt');});
 test('off guide silent',()=>{const f=fixture();eq(f.api.advise({...film,guideMode:'off',requested:true}).status,'silent');eq(f.calls,[]);});
 test('on demand requires request',()=>eq(fixture().api.advise(film).status,'silent'));
 test('requested guide routed',()=>eq(fixture().api.advise({...film,requested:true}).advice,['guide']));
 test('FM topic routes to existing advisor',()=>{const f=fixture();eq(f.api.advise({...film,world:'fm',requested:true,gameMode:'league',topic:'tactics'}).advice.topic,'tactics');eq(f.calls[0][1].mode,'league');});
 test('music guide not invented',()=>eq(fixture().api.advise({...film,world:'music',requested:true}).status,'unsupported'));
 test('memory owner cannot be overridden',()=>{const f=fixture();f.api.context({...film,owner:'bob',includeShared:true});eq(f.calls[0][1],{actor:'alice',world:'film',project:'p',includeShared:true});});
 return out;
}
for(const c of gatewayChecks(createAssistantGateway))test(c.name,()=>assert.ok(c.pass,c.error));

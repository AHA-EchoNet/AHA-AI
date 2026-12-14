import test from 'node:test';
import assert from 'node:assert/strict';
import {createLearningGuide} from './learning-guide.mjs';
function integrationChecks(factory){
 const out=[];const test=(name,fn)=>{try{fn();out.push({name,pass:true});}catch(e){out.push({name,pass:false,error:String(e)});}};
 const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error('Expected '+JSON.stringify(b)+', got '+JSON.stringify(a));};
 const req={actor:'alice',world:'film',project:'demo',mode:'on-demand',requested:true};
 function fixture({items=[{topic:'dialogue',action:{action:'music',args:{db:-12}},revision:3}],allow=true}={}){
   const calls=[];
   const fn=factory({guide:r=>{calls.push(['guide',r]);if(!allow)throw Error('forbidden');return items;},profiles:{get:r=>{calls.push(['profile',r]);return {enabled:true,level:'advanced'};}},adapt:({advice,profile})=>{calls.push(['adapt',advice.topic]);return {...advice,guidance:profile.level};}});
   return {fn,calls};
 }
 test('empty guide never reads profile',()=>{const f=fixture({items:[]});eq(f.fn(req),[]);eq(f.calls.length,1);});
 test('authenticated actor determines owner',()=>{const f=fixture();f.fn({...req,owner:'bob'});eq(f.calls[1],['profile',{actor:'alice',owner:'alice',world:'film'}]);});
 test('world-specific profile selected',()=>{const f=fixture();f.fn({...req,world:'fm'});eq(f.calls[1][1].world,'fm');});
 test('guide rejection prevents profile access',()=>{const f=fixture({allow:false});let denied=false;try{f.fn(req);}catch(e){denied=e.message==='forbidden';}eq(denied,true);eq(f.calls.length,1);});
 test('original action and revision preserved by adapter',()=>{const f=fixture();const [a]=f.fn(req);eq(a.action,{action:'music',args:{db:-12}});eq(a.revision,3);eq(a.guidance,'advanced');});
 test('profile read once for multiple tips',()=>{const f=fixture({items:[{topic:'a'},{topic:'b'}]});eq(f.fn(req).length,2);eq(f.calls.filter(c=>c[0]==='profile').length,1);});
 return out;
}
for(const c of integrationChecks(createLearningGuide))test(c.name,()=>assert.ok(c.pass,c.error));

import assert from 'node:assert/strict';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
const root=process.argv[2];
if(!root) throw Error('Provide path to pinned History-Go checkout');
const load=path=>import(pathToFileURL(resolve(root,'js/Civication/ai',path)));
const {buildCalendar}=await load('calendar-engine.mjs');
const {startPilot,advancePilot}=await load('autonomous-pilot.mjs');
const {reconcileEconomy}=await load('household-economy.mjs');
const {societySnapshot}=await load('society-metrics.mjs');
const config={population:12,openingBalanceOre:10000,foodReserveOre:70000,rentOre:850000,fixedOre:90000,wageOrePerHour:18000,workDurationMinutes:60,days:30,aidCapsOre:[0,2000,7000]};
function fixture(cap){
 const agents=Object.fromEntries(Array.from({length:config.population},(_,i)=>['npc:'+i,{kind:'npc',placeId:'home',homeId:'home',balanceOre:config.openingBalanceOre,busyUntil:0,mobilityPolicy:{modes:['walk']}}]));
 const profiles=Object.fromEntries(Object.keys(agents).map((id,i)=>[id,{needs:{hunger:0,fatigue:0},interests:['music'],economyPolicy:{foodReserveOre:config.foodReserveOre,aidDailyCapOre:cap,rentOre:config.rentOre,fixedOre:config.fixedOre,work:i%2===0?{eventId:'work',wageOrePerHour:config.wageOrePerHour,weekdays:[0,1,2,3,4],startMinute:0,endMinute:120}:null}}]));
 const city={version:1,places:{home:{opening:[[0,168]],socialAllowed:true}},routes:[]};
 const events=[{id:'work',kind:'work',placeId:'home',durationMinutes:config.workDurationMinutes,priceOre:0}];
 return startPilot(buildCalendar({city,hour:0,agents,venues:{home:{capacity:config.population}}},events),profiles,{synthetic:true});
}
function sample(s){
 const snap=societySnapshot(s);
 assert.equal(snap.ledgerErrors,0); assert.equal(snap.accountCount,config.population);
 const groups={work:[],noWork:[]};
 for(const id of Object.keys(s.economy.accounts)){
  const a=reconcileEconomy(s,id);assert(a.ok);
  groups[Number(id.split(':')[1])%2===0?'work':'noWork'].push(a);
 }
 const group=xs=>({n:xs.length,...Object.fromEntries(['balanceOre','earnedOre','paidWagesOre','unpaidOre','aidOre','arrearsOre','billsPaidOre','workMinutes'].map(k=>[k,xs.reduce((n,a)=>n+a[k],0)])),belowReserve:xs.filter(a=>a.balanceOre<config.foodReserveOre).length});
 const {day,cashOre,cashGini,paidWagesOre,aidOre,arrearsOre,ledgerErrors}=snap;
 return {day,cashOre,cashGini,paidWagesOre,aidOre,arrearsOre,ledgerErrors,groups:Object.fromEntries(Object.entries(groups).map(([k,v])=>[k,group(v)]))};
}
const scenarios=config.aidCapsOre.map(cap=>{
 let s=fixture(cap);const snapshots=[sample(s)];
 for(let d=1;d<=config.days;d++){s=advancePilot(s,s.calendar.minute+1440);snapshots.push(sample(s));}
 return {aidDailyCapOre:cap,snapshots};
});
for(const scenario of scenarios){
 assert.equal(scenario.snapshots.length,31);
 assert.equal(scenario.snapshots[0].cashGini,0);
 assert.equal(scenario.snapshots[30].groups.work.paidWagesOre,scenarios[0].snapshots[30].groups.work.paidWagesOre);
 assert.equal(scenario.snapshots[30].groups.noWork.paidWagesOre,0);
}
console.log(JSON.stringify({synthetic:true,config,scenarios},null,2));

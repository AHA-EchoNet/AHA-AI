import assert from 'node:assert/strict';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
const root=process.argv[2];
if(!root) throw Error('Provide pinned History-Go checkout');
const load=path=>import(pathToFileURL(resolve(root,'js/Civication/ai',path)));
const {buildCalendar}=await load('calendar-engine.mjs');
const {startPilot,advancePilot}=await load('autonomous-pilot.mjs');
const {reconcileEconomy}=await load('household-economy.mjs');
const {societySnapshot}=await load('society-metrics.mjs');
const config={population:12,days:90,openingBalanceOre:10000,foodReserveOre:70000,aidDailyCapOre:2000,rentOre:850000,fixedOre:90000,wageOrePerHour:18000,workDurationMinutes:60,aptitude:1,courseMinutes:60,initialJobs:6,expandDay:30,studySlots:[6,12],expandedJobs:[6,12]};
function fixture(studySlots,expandedJobs,relief=false){
 const agents=Object.fromEntries(Array.from({length:config.population},(_,i)=>['npc:'+i,{kind:'npc',placeId:'home',homeId:'home',balanceOre:config.openingBalanceOre,busyUntil:0,mobilityPolicy:{modes:['walk']}}]));
 const profiles=Object.fromEntries(Object.keys(agents).map(id=>[id,{needs:{hunger:0,fatigue:0},interests:['trade'],careerPolicy:{enabled:true,aptitude:config.aptitude},economyPolicy:{foodReserveOre:config.foodReserveOre,aidDailyCapOre:config.aidDailyCapOre,rentOre:config.rentOre,fixedOre:config.fixedOre,work:null}}]));
 const city={version:1,places:{home:{opening:[[0,168]],socialAllowed:true}},routes:[]};
 const events=[{id:'work',kind:'work',placeId:'home',durationMinutes:60,priceOre:0},{id:'study',kind:'study',placeId:'home',durationMinutes:60,priceOre:0}];
 if(relief)events.push({id:'free-meal',kind:'meal',placeId:'home',durationMinutes:60,priceOre:0,relief:100},{id:'free-rest',kind:'rest',placeId:'home',durationMinutes:60,priceOre:0,relief:100});
 const careerCatalog={courses:[{id:'trade-course',certificate:'trade-cert',topicId:'trade',requiredMinutes:60,prerequisites:[],eventId:'study',dailyStudySlots:studySlots,questions:Array.from({length:4},(_,i)=>({id:'q'+i,prompt:'Synthetic question '+i,options:['A','B','C'],correct:0})),passCount:3}],jobs:[{id:'trade-job',positions:config.initialJobs,topicId:'trade',requires:['trade-cert'],wageOrePerHour:config.wageOrePerHour,weekdays:[0,1,2,3,4],startMinute:0,endMinute:120,opensDay:0,eventId:'work'}],marketChanges:expandedJobs===config.initialJobs?[]:[{jobId:'trade-job',day:config.expandDay,positions:expandedJobs}]};
 return startPilot(buildCalendar({city,hour:0,agents,venues:{home:{capacity:config.population}}},events),profiles,{synthetic:true,careerCatalog});
}
function sample(s){
 const snap=societySnapshot(s);
 assert.equal(snap.ledgerErrors,0);assert.equal(snap.accountCount,config.population);
 const people=Object.keys(s.economy.accounts).sort().map(id=>{
  const a=reconcileEconomy(s,id),c=s.career.actors[id];assert(a.ok);
  return {id,qualified:c.certificates.length>0,employed:c.jobId!==null,paidWagesOre:a.paidWagesOre,unpaidOre:a.unpaidOre,aidOre:a.aidOre,arrearsOre:a.arrearsOre,balanceOre:a.balanceOre,workMinutes:a.workMinutes};
 });
 assert(snap.employed<=snap.positions);
 assert(people.every(p=>!p.employed||p.qualified));
 return {...Object.fromEntries(['day','qualified','employed','positions','hires','jobLosses','cashGini','cashOre','paidWagesOre','aidOre','arrearsOre','ledgerErrors'].map(k=>[k,snap[k]])),needs:{hunger:Math.max(...Object.values(s.profiles).map(p=>p.needs.hunger)),fatigue:Math.max(...Object.values(s.profiles).map(p=>p.needs.fatigue))},people};
}
const scenarios=[];
for(const studySlots of config.studySlots)for(const expandedJobs of config.expandedJobs){
 let s=fixture(studySlots,expandedJobs),snapshots=[sample(s)];
 for(let d=1;d<=config.days;d++){s=advancePilot(s,s.calendar.minute+1440);snapshots.push(sample(s));}
 assert.equal(snapshots.length,91);
 scenarios.push({studySlots,expandedJobs,snapshots,hires:s.career.hires,certificates:Object.entries(s.career.actors).flatMap(([id,a])=>a.certificates.map(c=>({id,...c})))});
}
// Diagnostic: qualification bottleneck with free relief events; not a full 90-day policy comparison.
let diagnostic=fixture(6,12,true);
const reliefSnapshots=[sample(diagnostic)];
for(let d=1;d<=7;d++){diagnostic=advancePilot(diagnostic,diagnostic.calendar.minute+1440);reliefSnapshots.push(sample(diagnostic));}
console.log(JSON.stringify({synthetic:true,config,scenarios,diagnostic:{studySlots:6,freeRelief:true,days:7,snapshots:reliefSnapshots}},null,2));

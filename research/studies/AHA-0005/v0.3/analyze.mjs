import assert from 'node:assert/strict';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
const root=process.argv[2];if(!root)throw Error('Provide pinned History-Go checkout');
const load=path=>import(pathToFileURL(resolve(root,'js/Civication/ai',path)));
const {buildCalendar}=await load('calendar-engine.mjs');
const {startPilot,advancePilot,publicFinanceReview}=await load('autonomous-pilot.mjs');
const {reconcileEconomy}=await load('household-economy.mjs');
const {societySnapshot}=await load('society-metrics.mjs');
const config={population:4,days:30,openingBalanceOre:150000,foodReserveOre:70000,rentOre:850000,fixedOre:90000,wageOrePerHour:18000,workDurationMinutes:120,workStart:480,workEnd:960,mealPriceOre:6000,wageTaxBps:2000,jobPositions:2,openingTreasuryOre:600000};
function fixture(aidCap,openingTreasury){
 const agents=Object.fromEntries(Array.from({length:config.population},(_,i)=>['npc:'+i,{kind:'npc',placeId:'home',homeId:'home',balanceOre:config.openingBalanceOre,busyUntil:0,mobilityPolicy:{modes:['walk']}}]));
 const profiles=Object.fromEntries(Object.keys(agents).map(id=>[id,{needs:{hunger:0,fatigue:0},interests:['trade'],careerPolicy:{enabled:true,aptitude:1},economyPolicy:{foodReserveOre:config.foodReserveOre,aidDailyCapOre:aidCap,rentOre:config.rentOre,fixedOre:config.fixedOre,work:null}}]));
 const city={version:1,places:{home:{opening:[[0,168]],socialAllowed:true}},routes:[]};
 const events=[{id:'work',kind:'work',placeId:'home',durationMinutes:120,priceOre:0},{id:'study',kind:'study',placeId:'home',durationMinutes:60,priceOre:0},{id:'meal',kind:'meal',placeId:'home',durationMinutes:60,priceOre:config.mealPriceOre,relief:100},{id:'rest',kind:'rest',placeId:'home',durationMinutes:120,priceOre:0,relief:100}];
 const careerCatalog={courses:[{id:'trade-course',certificate:'trade-cert',topicId:'trade',requiredMinutes:60,prerequisites:[],eventId:'study',dailyStudySlots:4,questions:Array.from({length:4},(_,i)=>({id:'q'+i,prompt:'Synthetic question '+i,options:['A','B','C'],correct:0})),passCount:3}],jobs:[{id:'trade-job',positions:config.jobPositions,topicId:'trade',requires:['trade-cert'],wageOrePerHour:config.wageOrePerHour,weekdays:[0,1,2,3,4],startMinute:config.workStart,endMinute:config.workEnd,opensDay:0,eventId:'work'}]};
 return startPilot(buildCalendar({city,hour:0,agents,venues:{home:{capacity:config.population}}},events),profiles,{synthetic:true,careerCatalog,publicFinance:{synthetic:true,accepted:true,openingCashOre:openingTreasury,wageTaxBps:config.wageTaxBps}});
}
const columns=['day','qualified','employed','cashGini','cashOre','paidWagesOre','wageTaxOre','aidOre','arrearsOre','spentOre','treasuryOre','mealEvents','restEvents','workMinutes','maxHunger','maxFatigue','ledgerErrors'];
function sample(s,openingTreasury){
 const snap=societySnapshot(s),t=publicFinanceReview(s),bookings=new Map(s.calendar.bookings.map(b=>[b.id,b.eventId]));
 assert.equal(snap.ledgerErrors,0);assert.equal(snap.accountCount,config.population);
 const people=Object.keys(s.economy.accounts).sort().map(id=>{
  const a=reconcileEconomy(s,id),c=s.career.actors[id],p=s.profiles[id];assert(a.ok);
  const legs=s.calendar.legs.filter(l=>l.actorId===id&&l.type==='event'&&l.status==='completed');
  const mealEvents=legs.filter(l=>bookings.get(l.bookingId)==='meal').length,restEvents=legs.filter(l=>bookings.get(l.bookingId)==='rest').length;
  assert.equal(a.spentOre,mealEvents*config.mealPriceOre);
  return {id,qualified:c.certificates.length>0,employed:c.jobId!==null,paidWagesOre:a.paidWagesOre,wageTaxOre:a.wageTaxPaidOre,aidOre:a.aidOre,arrearsOre:a.arrearsOre,balanceOre:a.balanceOre,spentOre:a.spentOre,billsPaidOre:a.billsPaidOre,workMinutes:a.workMinutes,mealEvents,restEvents,hunger:p.needs.hunger,fatigue:p.needs.fatigue};
 });
 const sum=k=>people.reduce((n,p)=>n+p[k],0);
 assert.equal(t.taxOre,sum('wageTaxOre'));assert.equal(t.assistanceOre,sum('aidOre'));
 assert.equal(t.balanceOre,openingTreasury+t.taxOre-t.assistanceOre);assert(t.balanceOre>=0);
 assert.equal(snap.cashOre,config.population*config.openingBalanceOre+sum('paidWagesOre')-t.taxOre+t.assistanceOre-sum('spentOre')-sum('billsPaidOre'));
 const row={...snap,wageTaxOre:t.taxOre,treasuryOre:t.balanceOre,mealEvents:sum('mealEvents'),restEvents:sum('restEvents'),workMinutes:sum('workMinutes'),maxHunger:Math.max(...people.map(p=>p.hunger)),maxFatigue:Math.max(...people.map(p=>p.fatigue))};
 return {row:columns.map(k=>row[k]),people};
}
const scenarios=[];
for(const [aidCap,openingTreasury] of [[0,config.openingTreasuryOre],[30000,config.openingTreasuryOre],[30000,0]]){
 let s=fixture(aidCap,openingTreasury),daily=[],checkpoints=[];
 for(let d=0;d<=config.days;d++){if(d)s=advancePilot(s,s.calendar.minute+1440);const {row,people}=sample(s,openingTreasury);daily.push(row);if([0,7,14,21,30].includes(d))checkpoints.push({day:d,people});}
 scenarios.push({aidDailyCapOre:aidCap,openingTreasuryOre:openingTreasury,daily,checkpoints});
 process.stderr.write('completed '+aidCap+'/'+openingTreasury+'\n');
}
console.log(JSON.stringify({synthetic:true,config,columns,scenarios}));

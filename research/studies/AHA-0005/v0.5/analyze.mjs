import assert from 'node:assert/strict';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
const root=process.argv[2];if(!root)throw Error('Provide pinned History-Go checkout');
const load=path=>import(pathToFileURL(resolve(root,'js/Civication/ai',path)));
const {buildCalendar,reserve,advanceCalendar}=await load('calendar-engine.mjs');
const {initializeEconomy,observeEconomy,planWork,reconcileEconomy,publicHouseholdFlows}=await load('household-economy.mjs');
const ids=['npc:A','npc:B','npc:C','npc:D'],orders=[ids,[ids[0],ids[1],ids[3],ids[2]]],config={days:90,openingBalanceOre:150000,foodReserveOre:70000,aidDailyCapOre:30000,rentOre:850000,fixedOre:90000,wageOrePerHour:18000,wageTaxBps:2000,workMinutes:480,consumptionTargetOre:30000,consumptionUnitOre:6000,openingTreasuryOre:[0,600000]};
const sum=xs=>xs.reduce((a,b)=>a+b,0);
function proportional(claims,budget,day){
 const total=sum(claims),spend=Math.min(total,budget);if(!total)return claims.map(()=>0);
 const rows=claims.map((need,i)=>{const n=BigInt(need)*BigInt(spend),d=BigInt(total);return {i,amount:Number(n/d),rem:n%d};});
 const rotate=(day-1)%ids.length,rank=i=>(i-rotate+ids.length)%ids.length;
 rows.sort((a,b)=>a.rem>b.rem?-1:a.rem<b.rem?1:rank(a.i)-rank(b.i));
 let left=spend-sum(rows.map(r=>r.amount));
 for(const r of rows)if(left&&r.amount<claims[r.i]){r.amount++;left--;}
 assert.equal(left,0);return rows.sort((a,b)=>a.i-b.i).map(r=>r.amount);
}
function fixture(order){
 const agents=Object.fromEntries(order.map(id=>[id,{kind:'npc',placeId:'home',homeId:'home',balanceOre:config.openingBalanceOre,busyUntil:0,mobilityPolicy:{modes:['walk']}}]));
 const profiles=Object.fromEntries(order.map(id=>[id,{economyPolicy:{foodReserveOre:config.foodReserveOre,aidDailyCapOre:config.aidDailyCapOre,rentOre:config.rentOre,fixedOre:config.fixedOre,work:ids.indexOf(id)<2?{eventId:'work',wageOrePerHour:config.wageOrePerHour,weekdays:[0,1,2,3,4],startMinute:480,endMinute:960}:null}}]));
 const city={version:1,places:{home:{opening:[[0,168]],socialAllowed:true}},routes:[]};
 const events=[{id:'work',kind:'work',placeId:'home',durationMinutes:config.workMinutes,priceOre:0},...Array.from({length:5},(_,i)=>({id:'purchase-'+(i+1),kind:'routine',placeId:'home',durationMinutes:60,priceOre:config.consumptionUnitOre*(i+1)}))];
 const s={synthetic:true,calendar:buildCalendar({city,hour:0,agents,venues:{home:{capacity:4}}},events),profiles,decisions:0,publicFinance:{wageTaxBps:config.wageTaxBps}};
 initializeEconomy(s);assert.deepEqual(Object.keys(s.economy.accounts),order);return s;
}
const columns=['day','treasuryOre','taxOre','aidOre','grossWagesOre','arrearsOre','spentOre','cashOre','cashGini','unmetPurchaseOre','unfundedClaimOre','minPositiveCoverage','zeroTreasury'];
const personColumns=['balanceOre','aidOre','arrearsOre','spentOre','paidWagesOre','workMinutes','unmetPurchaseOre','unfundedClaimOre','daysBelowReserve'];
function simulate(order,openingTreasury,rule){
 const s=fixture(order),daily=[],checkpoints=[],history=[];
 const gaps=ids.map(()=>0),unfunded=ids.map(()=>0),low=ids.map(()=>0);
 const available=()=>{const t=publicHouseholdFlows(s);return openingTreasury+t.taxOre-t.assistanceOre;};
 const advances=t=>s.calendar=advanceCalendar(s.calendar,t);
 const snapshot=(day,coverage=1,claims=null,payouts=null)=>{
  const t=publicHouseholdFlows(s),a=ids.map(id=>reconcileEconomy(s,id));assert(a.every(p=>p.ok));
  const cash=a.map(x=>x.balanceOre).sort((x,y)=>x-y),total=sum(cash),gini=total?sum(cash.map((x,i)=>(2*(i+1)-cash.length-1)*x))/(cash.length*total):0;
  const treasury=available();assert(treasury>=0);assert.equal(t.taxOre,sum(a.map(x=>x.wageTaxPaidOre)));assert.equal(t.assistanceOre,sum(a.map(x=>x.aidOre)));
  assert.equal(total,ids.length*config.openingBalanceOre+sum(a.map(x=>x.paidWagesOre))-t.taxOre+t.assistanceOre-sum(a.map(x=>x.spentOre))-sum(a.map(x=>x.billsPaidOre)));
  daily.push([day,treasury,t.taxOre,t.assistanceOre,sum(a.map(x=>x.paidWagesOre)),sum(a.map(x=>x.arrearsOre)),sum(a.map(x=>x.spentOre)),total,gini,sum(gaps),sum(unfunded),coverage,treasury===0]);
  if([0,30,60,90].includes(day))checkpoints.push({day,people:a.map((x,i)=>[x.balanceOre,x.aidOre,x.arrearsOre,x.spentOre,x.paidWagesOre,x.workMinutes,gaps[i],unfunded[i],low[i]])});
  if(claims)history.push([day,claims,payouts]);
 };
 snapshot(0);
 for(let day=1;day<=config.days;day++){
  const start=(day-1)*1440;
  advances(start+480);planWork(s,480);advances(start+960);observeEconomy(s,available);
  for(const [i,id] of ids.entries()){
   const units=Math.min(5,Math.floor(s.calendar.agents[id].balanceOre/config.consumptionUnitOre));gaps[i]+=config.consumptionTargetOre-units*config.consumptionUnitOre;
   if(units){const r=reserve(s.calendar,{bookingId:JSON.stringify(['purchase',day,id]),eventId:'purchase-'+units,start:start+960,members:[id],accepted:[id]});assert(r.ok,r.reason);s.calendar=r.world;}
  }
  advances(day*1440);
  // The actual engine pays wages before assistance. Forecast that single step
  // from previously credited wage evidence; no pending events remain.
  const priorTax=publicHouseholdFlows(s).taxOre;
  const gross=ids.map(id=>day%7===0?s.economy.accounts[id].unpaidOre:0);
  const tax=gross.map(x=>Math.floor(x*config.wageTaxBps/10000));
  const claims=ids.map((id,i)=>Math.min(config.aidDailyCapOre,Math.max(0,config.foodReserveOre-(s.calendar.agents[id].balanceOre+gross[i]-tax[i]))));
  const budget=available()+sum(tax),before=ids.map(id=>s.economy.accounts[id].aidOre);
  if(rule==='proportional'){
   const cap=proportional(claims,budget,day);
   ids.forEach((id,i)=>s.profiles[id].economyPolicy.aidDailyCapOre=cap[i]);
  }
  observeEconomy(s,available);
  ids.forEach(id=>s.profiles[id].economyPolicy.aidDailyCapOre=config.aidDailyCapOre);
  const payouts=ids.map((id,i)=>s.economy.accounts[id].aidOre-before[i]);
  assert.equal(publicHouseholdFlows(s).taxOre,priorTax+sum(tax));assert.equal(sum(payouts),Math.min(budget,sum(claims)));assert(payouts.every((x,i)=>x>=0&&x<=claims[i]));
  if(rule==='proportional')assert.deepEqual(payouts,proportional(claims,budget,day));
  ids.forEach((id,i)=>{unfunded[i]+=claims[i]-payouts[i];if(s.calendar.agents[id].balanceOre<config.foodReserveOre)low[i]++;});
  snapshot(day,Math.min(...claims.map((x,i)=>x?payouts[i]/x:1)),claims,payouts);
 }
 return {rule,order,openingTreasuryOre:openingTreasury,daily,checkpoints,history};
}
const scenarios=[];
for(const opening of config.openingTreasuryOre)for(const rule of ['sequential','proportional'])for(const order of orders)scenarios.push(simulate(order,opening,rule));
for(const opening of config.openingTreasuryOre){const p=scenarios.filter(s=>s.rule==='proportional'&&s.openingTreasuryOre===opening);assert.deepEqual(p[0].daily,p[1].daily);assert.deepEqual(p[0].checkpoints,p[1].checkpoints);assert.deepEqual(p[0].history,p[1].history);}
console.log(JSON.stringify({synthetic:true,config,ids,columns,personColumns,historyColumns:['day','claimsOre','payoutsOre'],scenarios}));

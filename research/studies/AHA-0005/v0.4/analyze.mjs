import assert from 'node:assert/strict';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
const root=process.argv[2];if(!root)throw Error('Provide pinned History-Go checkout');
const load=path=>import(pathToFileURL(resolve(root,'js/Civication/ai',path)));
const {buildCalendar}=await load('calendar-engine.mjs');
const {initializeEconomy,observeEconomy,reconcileEconomy,publicHouseholdFlows}=await load('household-economy.mjs');
const ids=['npc:A','npc:B','npc:C','npc:D'];
const layouts=[{id:'equal',claimsOre:[30000,30000,30000,30000]},{id:'mixed',claimsOre:[30000,20000,10000,0]}];
const budgetsOre=[0,1,30000,60000,100000,120000,150000];
const permute=xs=>xs.length?xs.flatMap((x,i)=>permute(xs.filter((_,j)=>i!==j)).map(p=>[x,...p])):[[]];
const orders=permute(ids);
const sum=xs=>xs.reduce((a,b)=>a+b,0);
// Hamilton allocation: largest remainder, stable ID breaks integer-ore ties.
// This allocates relative to capped eligible demands, not income or total debt.
function proportional(claims,budget){
 const total=sum(Object.values(claims)),spend=Math.min(total,budget);
 if(!total)return Object.fromEntries(ids.map(id=>[id,0]));
 const rows=ids.map(id=>{const n=BigInt(claims[id])*BigInt(spend),d=BigInt(total);return {id,n:Number(n/d),rem:n%d};});
 let left=spend-sum(rows.map(r=>r.n));
 rows.sort((a,b)=>a.rem>b.rem?-1:a.rem<b.rem?1:a.id<b.id?-1:1);
 for(const r of rows){if(left&&r.n<claims[r.id]){r.n++;left--;}}
 assert.equal(left,0);
 return Object.fromEntries(rows.map(r=>[r.id,r.n]));
}
function oneDay(order,claims,budget,allocated=null){
 const reserve=70000;
 const agents=Object.fromEntries(order.map(id=>[id,{kind:'npc',placeId:'home',homeId:'home',balanceOre:reserve-claims[id],busyUntil:0,mobilityPolicy:{modes:['walk']}}]));
 const profiles=Object.fromEntries(order.map(id=>[id,{needs:{hunger:0,fatigue:0},interests:[],economyPolicy:{foodReserveOre:reserve,aidDailyCapOre:allocated===null?30000:allocated[id],rentOre:0,fixedOre:0,work:null}}]));
 const city={version:1,places:{home:{opening:[[0,168]],socialAllowed:true}},routes:[]};
 const s={synthetic:true,calendar:buildCalendar({city,hour:0,agents,venues:{home:{capacity:ids.length}}},[]),profiles};
 initializeEconomy(s);assert.deepEqual(Object.keys(s.economy.accounts),order);
 s.calendar.minute=1440;
 const available=()=>budget-publicHouseholdFlows(s).assistanceOre;
 observeEconomy(s,available);
 const values=ids.map(id=>{const a=reconcileEconomy(s,id);assert(a.ok);assert(a.aidOre<=claims[id]);assert.equal(a.balanceOre,reserve-claims[id]+a.aidOre);return a.aidOre;});
 assert.equal(sum(values),Math.min(budget,sum(Object.values(claims))));
 assert.equal(available(),budget-sum(values));assert(available()>=0);
 if(allocated)assert.deepEqual(values,ids.map(id=>allocated[id]));
 return {order,payoutOre:values,remainingOre:available()};
}
const experiments=[];
for(const layout of layouts)for(const budget of budgetsOre){
 const claims=Object.fromEntries(ids.map((id,i)=>[id,layout.claimsOre[i]])),target=proportional(claims,budget);
 const baseline=orders.map(order=>oneDay(order,claims,budget));
 const candidate=orders.map(order=>oneDay(order,claims,budget,target));
 const range=rows=>ids.map((id,i)=>Math.max(...rows.map(r=>r.payoutOre[i]))-Math.min(...rows.map(r=>r.payoutOre[i])));
 const unique=rows=>new Set(rows.map(r=>JSON.stringify(r.payoutOre))).size;
 const maximumWithin=rows=>Math.max(...rows.map(r=>Math.max(...r.payoutOre)-Math.min(...r.payoutOre)));
 const minCoverage=rows=>Math.min(...rows.flatMap(r=>r.payoutOre.map((p,i)=>layout.claimsOre[i]>0?p/layout.claimsOre[i]:1)));
 assert.equal(unique(candidate),1);assert(range(candidate).every(v=>v===0));
 experiments.push({layout:layout.id,claimsOre:layout.claimsOre,budgetOre:budget,baseline:{uniqueVectors:unique(baseline),perActorRangeOre:range(baseline),maxPayoutGapOre:maximumWithin(baseline),minCoverage:minCoverage(baseline),runs:baseline},candidate:{uniqueVectors:unique(candidate),perActorRangeOre:range(candidate),maxPayoutGapOre:maximumWithin(candidate),minCoverage:minCoverage(candidate),runs:candidate}});
}
console.log(JSON.stringify({synthetic:true,scope:'single daily settlement, no other flows',ids,layouts,budgetsOre,permutations:orders.length,experiments}));

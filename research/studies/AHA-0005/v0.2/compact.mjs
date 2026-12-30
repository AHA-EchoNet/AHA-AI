import fs from 'node:fs';
const j=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const checkpointDays=new Set([0,1,2,7,30,31,60,90]);
const dailyColumns=['day','qualified','employed','positions','hires','jobLosses','cashGini','cashOre','paidWagesOre','aidOre','arrearsOre','ledgerErrors','maxHunger','maxFatigue'];
const personColumns=['id','qualified','employed','paidWagesOre','unpaidOre','aidOre','arrearsOre','balanceOre','workMinutes'];
function compact(s){
 const {snapshots,...rest}=s;
 return {...rest,daily:snapshots.map(x=>dailyColumns.map(k=>k==='maxHunger'?x.needs.hunger:k==='maxFatigue'?x.needs.fatigue:x[k])),checkpoints:snapshots.filter(x=>checkpointDays.has(x.day)).map(({day,people})=>({day,people:people.map(p=>personColumns.map(k=>p[k]))}))};
}
console.log(JSON.stringify({synthetic:j.synthetic,config:j.config,dailyColumns,personColumns,scenarios:j.scenarios.map(compact),diagnostic:compact(j.diagnostic)}));

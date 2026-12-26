"use strict";
const {readFileSync}=require("node:fs");
const {join}=require("node:path");
const {compare,suggest}=require("./academy-lm-149.cjs");
const {trainingPairs}=require("./academy-training-149.cjs");
const {load}=require("./academy-data-148.cjs");

// Reuse the original fixed pairs verbatim without modifying the frozen 14.8 evaluator.
function original(){
  const src=readFileSync(join(__dirname,"academy-eval-148.cjs"),"utf8");
  const pairs=JSON.parse(src.match(/const pairs=(\[[\s\S]*?\]);/)[1]);
  if(pairs.length!==16) throw Error("Check 14.8 benchmark");
  return pairs.map(([first,x,y,last])=>[first+" "+x+" "+last+".",first+" "+y+" "+last+"."]);
}

// Distinct nouns and predicates. Include multiword subjects, unseen verbs and fronted phrases.
const heldout=[
  ["ute","barna","spiller","fotball"],
  ["etter pausen","leseren","leser","videre"],
  ["før middag","forfatteren","skriver","et brev"],
  ["likevel","sjåføren","stopper","ved brua"],
  ["inne","koret","synger","en vise"],
  ["deretter","bussen","kjører","mot sentrum"],
  ["først","telefonen","ringer","på kontoret"],
  ["plutselig","døren","åpner","seg"],
  ["på søndag","det lille biblioteket","stenger","tidlig"],
  ["ved elva","den gamle mølla","ligger","i skyggen"],
  ["i den nye bydelen","familien","bor","i en leilighet"],
  ["etter den lange turen","gutten","sover","godt"],
  ["snart","båten","legger","til ved brygga"],
  ["om våren","snøen","smelter","i fjellet"],
  ["hver fredag","orkesteret","øver","i salen"],
  ["langt mot nord","fuglene","hekker","i kolonier"]
];
function benchmarks(){
  const inversion=[],main=[],sub=[];
  for(const [f,s,v,t] of heldout){
    inversion.push([f+" "+v+" "+s+" "+t+".",f+" "+s+" "+v+" "+t+"."]);
    const a=s+" "+v+" ikke "+t+".", b=s+" ikke "+v+" "+t+".";
    main.push([a,b]);
    const prefix=["hun tror at ","vi blir her fordi ","han spør om ","vi ser at "][sub.length%4];
    sub.push([prefix+b,prefix+a]);
  }
  return {original:original(),inversion,main,sub};
}
// Reorder the first two words in affirmative held-out declaratives. This probes
// sensitivity to a synthetic disturbance, not a gold standard of Norwegian grammar.
function natural(){
  const {train,...sets}=load();
  const unique=new Set(Object.values(sets).flat().flatMap(text=>text.split(/(?<=[.!?]) +/)));
  const rows=[];
  for(const text of unique){
    if(!/^[a-zæøå]+ (ble|var|er|har|ligger|står|gir|viser|rommer|binder|fikk|knytter|inngår|går|lå|hadde|åpnet) .+\.$/.test(text)) continue;
    if(/^(her|der|nå|senere|derfor) /.test(text)) continue;
    const [a,b,...rest]=text.split(" ");
    rows.push([text,[b,a,...rest].join(" ")]);
  }
  return rows;
}
function measure(rows){
  const counts={n:rows.length,base:0,ranked:0,ties:0,repairs:0,changedCorrect:0};
  for(const [good,bad] of rows){
    const c=compare(good,bad);
    counts.base+=Number(c.baseline>0);
    counts.ranked+=Number(c.order>0);
    counts.ties+=Number(!c.order);
    counts.repairs+=Number(suggest(bad).text===good);
    counts.changedCorrect+=Number(suggest(good).changed);
  }
  return counts;
}
function evaluate(external){
  const groups=benchmarks();
  if(external) groups.natural=natural();
  const fitted=new Set(trainingPairs().flat());
  const result={};
  for(const [name,rows] of Object.entries(groups)){
    if(rows.flat().some(s=>fitted.has(s))) throw Error("Overlapping pairs");
    result[name]=measure(rows);
  }
  return result;
}
function report(){
  const {train,...sets}=load();
  const {benchmark,characterGain}=require("./academy-context-149.cjs");
  const {propose}=require("./academy-paragraph-149.cjs");
  const docs=Object.values(sets).flat();
  const triples=docs.map(s=>s.split(/(?<=[.!?]) +/).slice(0,3))
    .filter(xs=>xs.length===3 && xs.every(s=>s.length>=25 && /[.!?]$/.test(s)));
  const paragraphs={n:triples.length,base:0,ranked:0};
  for(const [a,b,c] of triples){
    const input=[a,c,b];
    paragraphs.base+=Number(propose(input,characterGain).order[1]===2);
    paragraphs.ranked+=Number(propose(input).order[1]===2);
  }
  return {syntax:evaluate(true),continuity:benchmark(docs),paragraphs};
}
if(require.main===module)
  console.log(JSON.stringify(process.env.HISTORY_GO_ROOT && process.env.AHA_ROOT?report():evaluate(false),null,2));
module.exports={benchmarks,evaluate,natural,report};

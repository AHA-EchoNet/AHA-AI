"use strict";
// Diagnostic only: evaluate frozen predictors on the already-examined 15.9 holdout.
const fs=require("node:fs"), {createHash}=require("node:crypto");
const {alphabet}=require("./academy-data-148.cjs");
const letter=c=>typeof c==="string" && /^[a-zæøå]$/.test(c);
function category(char,previous){
  if(char===" ")return "space";
  if(/[0-9]/.test(char))return "digit";
  if(!letter(char))return "punctuation";
  if(!letter(previous))return "word_start";
  return "word_internal";
}
function digest(value){return createHash("sha256").update(JSON.stringify(value)).digest("hex")}
function empty(){return {n:0,hits:0,top3:0,bits:0,confidence:0,bins:Array.from({length:10},()=>({n:0,hits:0,confidence:0}))}}
function update(r,p,y){
  if(p.length!==alphabet.length||p.some(x=>!Number.isFinite(x)||x<0)||Math.abs(p.reduce((a,b)=>a+b,0)-1)>1e-6||p[y]<=0)throw Error("Invalid prediction");
  const ranked=Array.from(p.keys()).sort((a,b)=>p[b]-p[a]||a-b);
  const confidence=p[ranked[0]],hit=Number(ranked[0]===y),bin=r.bins[Math.min(9,Math.floor(confidence*10))];
  r.n++;r.hits+=hit;r.top3+=Number(ranked.slice(0,3).includes(y));r.bits-=Math.log2(p[y]);r.confidence+=confidence;
  bin.n++;bin.hits+=hit;bin.confidence+=confidence;
}
const round=x=>Number(x.toFixed(6));
function summarize(r,calibration=true){
  if(!r.n)return {n:0,accuracy:null,top3:null,bits:null,...(calibration?{confidence:null,ece:null}:{})};
  return {n:r.n,accuracy:round(r.hits/r.n),top3:round(r.top3/r.n),bits:round(r.bits/r.n),
    ...(calibration?{confidence:round(r.confidence/r.n),ece:round(r.bins.reduce((s,b)=>s+Math.abs(b.hits-b.confidence),0)/r.n)}:{})};
}
function evaluate(test,predictors){
  if(!Array.isArray(test)||!test.length||test.some(t=>typeof t!=="string"||!t.length||[...t].some(c=>!alphabet.includes(c))))throw Error("Invalid normalized test");
  const groups=["all","space","digit","punctuation","word_start","word_internal"];
  const stats=Object.fromEntries(Object.keys(predictors).map(k=>[k,Object.fromEntries(groups.map(c=>[c,empty()]))]));
  for(const t of test)for(let i=0;i<t.length;i++){
    const char=t[i],y=alphabet.indexOf(char),group=category(char,t[i-1]),ctx=t.slice(Math.max(0,i-32),i);
    for(const [name,predict] of Object.entries(predictors)){
      const p=predict(ctx);update(stats[name].all,p,y);update(stats[name][group],p,y);
    }
  }
  return Object.fromEntries(Object.entries(stats).map(([name,rows])=>[name,Object.fromEntries(Object.entries(rows).map(([k,v])=>[k,summarize(v,k==="all")]))]));
}
function run(file){
  const frozen=require("./academy-159.json");
  const {test}=file?JSON.parse(fs.readFileSync(file,"utf8")):require("./academy-corpus-159.cjs").collect();
  if(digest(test)!==frozen.testDigest||test.length!==frozen.testDocuments||test.reduce((n,t)=>n+t.length,0)!==frozen.testCharacters)throw Error("Wrong frozen test set");
  const hybrid=require("./academy-lm-148.cjs"),base=hybrid.unpack(require("./academy-148.json"));
  const neural=require("./academy-neural-160.cjs"),weights=neural.open();
  const metrics=evaluate(test,{
    v148hybrid:ctx=>hybrid.predict(base,ctx),
    v148neural:ctx=>hybrid.predict(base,ctx,true),
    v160:ctx=>neural.predict(weights,ctx)
  });
  const models=Object.fromEntries(["academy-148.json","academy-160.json"].map(name=>[name,createHash("sha256").update(fs.readFileSync(require.resolve("./"+name))).digest("hex")]));
  return {version:161,diagnostic:true,independentHoldout:false,trainingPerformed:false,testDocuments:test.length,testDigest:frozen.testDigest,models,metrics};
}
if(require.main===module)console.log(JSON.stringify(run(process.argv[2]),null,2));
module.exports={category,digest,evaluate,summarize,empty,update,run};

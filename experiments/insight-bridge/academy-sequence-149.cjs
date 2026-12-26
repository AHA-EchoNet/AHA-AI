"use strict";
const {normalize}=require("./academy-data-148.cjs");
const {lexical}=require("./academy-context-149.cjs");
const {triples}=require("./academy-order-149.cjs");
const {createHash}=require("node:crypto");
const dot=(x,w)=>x.reduce((a,b,i)=>a+b*w[i],0);
const years=s=>(s.match(/\b[12][0-9]{3}\b/g)||[]).map(Number);
const flag=(s,re)=>Number(re.test(s));
function position(s){
  return [
    flag(s,/\b(i dag|dagens|nå|fortsatt|nåværende|i vår tid|fremdeles|framleis)\b/),
    flag(s,/^(senere|seinere|deretter|etter|likevel|siden|derfor|dermed|slik|nå|dette|samtidig|til slutt) /),
    flag(s,/\b(viser|knytter|minner|vitner|illustrerer|forteller|representerer|betydning|forbinder|synliggjør|formidler|spor|eksempel|betyr)\b/),
    flag(s,/\b(grunnlagt|startet|bygget|bygd|tegnet|reist|anlagt|etablert|oppført|åpnet|grunnla|grunnleggelsen|opprinnelig|opphav|første)\b/),
    flag(s,/\b(var|hadde|ble|lå|fikk|sto)\b/),
    flag(s,/\b(er|ligger|står|har|finnes)\b/),
    flag(s,/^(den|det|de|han|hun|her|der|dette|disse) /),
    flag(s,/^(stedet|området|historien|bygningen|anlegget|museet) /),
    Number(years(s).length>0),
    Math.log(s.length+1)
  ];
}
function link(a,b){
  const u=years(a).at(-1),v=years(b)[0];
  const sign=u && v?Math.sign(v-u):0;
  const [words,fragments,stems,,first]=lexical(a,b);
  return [sign,words,fragments,stems,first];
}
function features([a,b,c]){
  const x=position(b),y=position(c);
  const ab=link(a,b),ac=link(a,c),bc=link(b,c),cb=link(c,b);
  return [...x.map((v,i)=>v-y[i]),...ab.map((v,i)=>v-ac[i]),...bc.map((v,i)=>v-cb[i])];
}
function fit(rows){
  const weights=rows[0].map(()=>0);
  for(let epoch=0;epoch<150;epoch++){
    const grad=weights.map(()=>0);
    for(const row of rows){
      const step=1/(1+Math.exp(dot(row,weights)));
      row.forEach((v,i)=>grad[i]+=v*step);
    }
    grad.forEach((v,i)=>weights[i]+=.6*(v/rows.length-.04*weights[i]));
  }
  return weights.map(w=>+w.toFixed(8)||0);
}
function evaluate(margins,minimum){
  const accepted=margins.filter(x=>Math.abs(x)>=minimum && x!==0);
  return {total:margins.length,correct:margins.filter(x=>x>0).length,
    accepted:accepted.length,acceptedCorrect:accepted.filter(x=>x>0).length};
}
function train(docs){
  // Deterministic document folds. Each calibration example is scored out of fold.
  const rows=triples(docs).map(t=>({fold:createHash("sha256").update(t.join(" ")).digest()[0]%5,x:features(t.map(normalize))}));
  if(rows.length<100)throw Error("Insufficient training data");
  const margins=[];
  for(let k=0;k<5;k++){
    const w=fit(rows.filter(row=>row.fold!==k).map(row=>row.x));
    for(const row of rows)if(row.fold===k)margins.push(dot(row.x,w));
  }
  const threshold=[.25,.5,.75,1,1.25,1.5,2].find(t=>{
    const r=evaluate(margins,t);
    return r.accepted>=Math.ceil(rows.length*.10) && r.acceptedCorrect>=.8*r.accepted;
  })??null;
  return {version:"14.9",threshold,validation:evaluate(margins,threshold??Infinity),weights:fit(rows.map(r=>r.x))};
}
function assess(sentences,model=require("./academy-sequence-149.json")){
  if(!Array.isArray(sentences)||sentences.length!==3||sentences.some(s=>typeof s!=="string"||s.length>1000||!s.trim()||!/[.!?]$/.test(s)))
    throw Error("Expected three complete sentences");
  const margin=dot(features(sentences.map(normalize)),model.weights);
  const uncertain=model.threshold===null || Math.abs(margin)<model.threshold || !margin;
  const action=uncertain?"abstain":margin<0?"swap":"keep";
  const [a,b,c]=sentences;
  return {action,margin,proposal:action==="swap"?[a,c,b]:[a,b,c]};
}
function benchmark(docs,model=require("./academy-sequence-149.json")){
  return evaluate(triples(docs).map(t=>assess(t,model).margin),model.threshold??Infinity);
}
if(require.main===module){
  const args=process.argv.slice(2);
  const output=args[0]==="--train"?train(require("./academy-data-148.cjs").load().train):assess(args);
  console.log(JSON.stringify(output,null,2));
}
module.exports={train,assess,benchmark};

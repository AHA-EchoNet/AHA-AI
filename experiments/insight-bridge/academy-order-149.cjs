"use strict";
const {lexical}=require("./academy-context-149.cjs");
const {random}=require("./academy-lm-148.cjs");
const {normalize}=require("./academy-data-148.cjs");

function triples(docs){
  return docs.map(s=>s.split(/(?<=[.!?]) +/).slice(0,3))
    .filter(xs=>xs.length===3 && xs.every(s=>s.length>=25 && /[.!?]$/.test(s)));
}
function features(left,right){
  const a=normalize(left), b=normalize(right);
  const years=s=>(s.match(/\b[12][0-9]{3}\b/g)||[]).map(Number);
  const x=years(a),y=years(b);
  const last=x.at(-1),first=y[0];
  const now=s=>Number(/\b(i dag|nå|dagens|fortsatt|i vår tid)\b/.test(s));
  const back=s=>Number(/^(dette|disse|slik|derfor|dermed|senere|etterpå|siden|likevel|samtidig) /.test(s));
  const summary=s=>Number(/\b(viser|knytter|forteller|minner|betydning|vitner|illustrerer)\b/.test(s));
  // Never use the character model on the data it memorized.
  const p=lexical(a,b);
  return [...p,first && last?Math.sign(first-last):0,Number(!!first),Number(!!last),
    now(a),now(b),back(a),back(b),summary(a),summary(b),
    Math.log1p(a.length),Math.log1p(b.length),Number(/^(den|det|de|han|hun) /.test(b))];
}
function contrast([a,b,c]){
  const ab=features(a,b),bc=features(b,c),ac=features(a,c),cb=features(c,b);
  return ab.map((v,i)=>v+bc[i]-ac[i]-cb[i]);
}
const dot=(w,x)=>w.reduce((s,v,i)=>s+v*x[i],0);
function metrics(rows,weights){
  return {n:rows.length,
    ranked:rows.filter(x=>dot(weights,x)>0).length,ties:rows.filter(x=>dot(weights,x)===0).length};
}
function fitOrder(docs){
  const rows=triples(docs).map(contrast);
  const rng=random(149);
  for(let i=rows.length-1;i>0;i--){
    const j=Math.floor(rng()*(i+1));
    [rows[i],rows[j]]=[rows[j],rows[i]];
  }
  const validation=rows.splice(0,Math.ceil(rows.length/5));
  if(!rows.length) throw Error("Missing training paragraphs");
  const weights=rows[0].map(()=>0);
  for(let epoch=0;epoch<80;epoch++){
    for(const x of rows){
      const update=1/(1+Math.exp(dot(weights,x)));
      for(let i=0;i<weights.length;i++)
        weights[i]+=.045/(1+epoch/25)*(x[i]*update-.012*weights[i]);
    }
  }
  const fixed=weights.map(w=>+w.toFixed(8)||0);
  return {training:rows.length,validation:metrics(validation,fixed),weights:fixed};
}
function transition(a,b,model=require("./academy-order-149.json")){
  return dot(model.weights,features(a,b));
}
function orderBenchmark(docs,model=require("./academy-order-149.json")){
  return metrics(triples(docs).map(contrast),model.weights);
}
if(require.main===module){
  const {train,...sets}=require("./academy-data-148.cjs").load();
  if(process.argv[2]==="--train") console.log(JSON.stringify(fitOrder(train),null,2));
  else console.log(orderBenchmark(Object.values(sets).flat()));
}
module.exports={fitOrder,transition,orderBenchmark,triples};

"use strict";
const lm=require("./academy-lm-150.cjs");
// Bloom filter for six-token windows. False positives can reject a novel phrase.
function windowBits(ids){
  let a=2166136261,b=5381;
  for(const x of ids){a=Math.imul(a^x,16777619);b=Math.imul(b,33)^x;}
  return [0,1,2,3].map(i=>(a+i*(b|1))&2097151);
}
function buildFilter(docs,ids){
  const filter=new Uint8Array(1<<18);
  for(const doc of docs)for(const sentence of lm.sentences(doc)){
    const seq=sentence.map(w=>ids.get(w)??1);
    for(let i=6;i<=seq.length;i++)for(const bit of windowBits(seq.slice(i-6,i)))
      filter[bit>>3]|=1<<(bit&7);
  }
  return filter;
}
function seen(filter,window){
  return windowBits(window).every(bit=>filter[bit>>3]&(1<<(bit&7)));
}
function fit(){
  const {docs,counts}=require("./academy-data-151.cjs").training();
  const model=lm.fit(docs);
  const filter=Buffer.from(buildFilter(docs,new Map(model.vocab.map((w,i)=>[w,i])))).toString("base64");
  const compressed=require("node:zlib").gzipSync(JSON.stringify(model),{level:9});
  return {version:151,filter,counts,tokens:lm.words(docs.join(" ")).length,packed:compressed.toString("base64")};
}
function open(saved=require("./academy-151.json")){
  if(saved.version!==151)throw Error("Wrong model");
  const m=lm.unpack(JSON.parse(require("node:zlib").gunzipSync(Buffer.from(saved.packed,"base64"),{maxOutputLength:5000000})));
  m.filter=Buffer.from(saved.filter,"base64");
  if(m.filter.length!==1<<18)throw Error("Bad window filter");
  return m;
}
function random(seed){
  return ()=> (seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296;
}
const finite=new Set(("er var ble blir har hadde ligger lå står sto går gikk viser gir knytter forteller rommer "+
  "åpnet fikk kan skal må fører binder danner finnes ligger fungerer brukes gjør gjorde kom heter kalles ble "+
  "hører regnes framstår preger forbinder følger omfatter ligger vokste startet markerte markerer spiller "+
  "strekker utgjør viser vitner tilhører representerer minner ligger ser knyttes").split(" "));
const dangling=new Set("og i til fra for på av med ved som å en det de den et ei eller men at om rundt etter gjennom mellom under over uten da der også ble har er var hadde kan skal må blir mot sin sitt sine omkring siden før tallet fram helt tidlig sent senere nær blant".split(" "));
function options(m,h){
  const rows=[];
  for(let i=1;i<=Math.min(4,h.length);i++){
    const row=m.rows.get(h.slice(-i).join("."));
    if(!row)break;
    rows.push(row);
  }
  return rows;
}
function sample(m,start,rng,affinity){
  const parts=start.slice(),h=[2,...parts.map(w=>m.ids.get(w)??1)];
  let support=0,steps=0,run=0,hasVerb=parts.some(w=>finite.has(w));
  while(parts.length<=20){
    const rows=options(m,h);
    if(!rows.length)return null;
    const choices=[];let sum=0;
    for(const [id] of rows[0].counts){
      const word=m.vocab[id];
      if(id===1||id===2)continue;
      if(!id && (parts.length<6||!hasVerb||dangling.has(parts.at(-1))))continue;
      if(id && (parts.length===20||word.length===1&&word!=="i"&&word!=="å"||id===h.at(-1)))continue;
      if(id && parts.includes(word) && (word.length>3||parts.some((w,k)=>w===word && parts[k-1]===parts.at(-1))))continue;
      if(id && parts.length>=5 && seen(m.filter,[...h.slice(-5),id]))continue;
      if((word==="og"||word==="eller") && dangling.has(parts.at(-1)))continue;
      if(["tallet","årene","meter","kilometer","omkring"].includes(word))continue;
      let p=m.counts[id]/m.total,depth=0;
      for(const [j,row] of rows.entries()){
        const prior=1+row.counts.size*2,n=row.counts.get(id)||0;
        p=(p*prior+n)/(row.sum+prior);
        if(n)depth=j+1;
      }
      if(id && depth>=3 && run>=2)continue;
      const boost=!id?Math.max(1,parts.length-5):!hasVerb&&finite.has(word)?3:1;
      sum+=p**.95*boost*depth*(1+30*Math.min(2,affinity?.get(id)||0));
      choices.push([id,sum,depth]);
    }
    if(!choices.length)return null;
    const r=rng()*sum;
    const [id,,depth]=choices.find(c=>r<c[1]);
    steps++;support+=depth;
    if(!id)return {text:parts[0][0].toUpperCase()+parts.join(" ").slice(1)+".",score:support/steps - .035*Math.abs(parts.length-10)};
    parts.push(m.vocab[id]);h.push(id);
    run=depth>=3?run+1:0;
    hasVerb||=finite.has(m.vocab[id]);
  }
  return null;
}
function generate(m,prompt,seed=151,adjust=null,affinity=null){
  const start=lm.words(prompt);
  if(!start.length||start.length>8)return {reason:"length"};
  if(!m.ids.has(start.at(-1))||!m.rows.has(String(m.ids.get(start.at(-1)))))return {reason:"unknown"};
  const rng=random(seed);
  for(let j=0;j<8;j++)rng();
  let best=null;
  for(let attempt=0;attempt<36;attempt++){
    const candidate=sample(m,start,rng,affinity);
    if(candidate && adjust)candidate.score+=adjust(candidate.text);
    if(candidate && (!best||candidate.score>best.score))best=candidate;
  }
  return best||{reason:"no-ending"};
}
if(require.main===module){
  const [arg,seed]=process.argv.slice(2);
  if(arg==="--train")console.log(JSON.stringify(fit()));
  else console.log(generate(open(),arg||"stedet",Number(seed||151)));
}
module.exports={generate,fit,open,seen,buildFilter};

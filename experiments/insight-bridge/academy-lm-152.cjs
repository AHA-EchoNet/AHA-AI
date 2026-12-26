"use strict";
const {words}=require("./academy-lm-150.cjs");
const base=require("./academy-lm-151.cjs");
function fit(m,docs){
  const df=new Map(),edges=new Map();
  const records=docs.map(doc=>[...new Set(words(doc).filter(w=>w.length>=4).map(w=>m.ids.get(w)).filter(id=>id>=3))]);
  for(const row of records)for(const i of row)df.set(i,(df.get(i)||0)+1);
  for(const [id,n]of df)if(n>=4&&n<=docs.length*.17)edges.set(id,new Map());
  for(const row of records){
    const ids=row.filter(i=>edges.has(i));
    for(const i of ids)for(const j of ids)if(i!==j){
      const counts=edges.get(i);
      counts.set(j,(counts.get(j)||0)+1);
    }
  }
  const rows=[];
  for(const [i,counts] of edges){
    const best=[];
    for(const [j,n] of counts){
      if(n<3)continue;
      const scale=df.get(i)*df.get(j);
      const weight=n/(n+4)*Math.log2(n*docs.length/scale)*n/Math.sqrt(scale);
      if(weight>.08)best.push([j,+weight.toFixed(3)]);
    }
    best.sort((a,b)=>b[1]-a[1]||a[0]-b[0]);
    if(best.length)rows.push([i,...best.slice(0,24).flat()]);
  }
  return {version:152,documents:docs.length,rows};
}
function open(m,data=require("./academy-152.json")){
  if(data.version!==152||data.documents!==m.documents)throw Error("Model mismatch");
  const graph=new Map();
  for(const [i,...pairs] of data.rows){
    const neighbors=new Map();
    if(!m.vocab[i]||graph.has(i)||pairs.length%2)throw Error("Invalid row");
    for(let j=0;j<pairs.length;j+=2){
      const k=pairs[j],w=pairs[j+1];
      if(!m.vocab[k]||i===k||neighbors.has(k)||!Number.isFinite(w)||w<=0)throw Error("Invalid edge");
      neighbors.set(k,w);
    }
    graph.set(i,neighbors);
  }
  return {m,graph};
}
function profile({m,graph},text,limit=32){
  const ids=new Set(words(text).slice(-limit).map(w=>m.ids.get(w)));
  const scores=new Map();
  for(const i of ids){
    const n=graph.get(i);
    if(!n)continue;
    const max=Math.max(...n.values());
    for(const [j,v]of n)if(!ids.has(j))scores.set(j,(scores.get(j)||0)+v/(.4+max));
  }
  return scores;
}
function related(model,text){
  return [...profile(model,text)].sort((a,b)=>b[1]-a[1]).slice(0,8).map(([id])=>model.m.vocab[id]);
}
function relevance(model,scores,tokens){
  let value=0;
  for(const w of new Set(tokens))value+=scores.get(model.m.ids.get(w))||0;
  return value/Math.sqrt(Math.max(1,tokens.length));
}
function generate(model,prompt,seed=152,background=""){
  const scores=profile(model,background+" "+prompt);
  const n=words(prompt).length;
  for(const word of words(background+" "+prompt).slice(-32)){
    const id=model.m.ids.get(word);
    if(model.graph.has(id) && !words(prompt).includes(word))scores.set(id,1);
  }
  return base.generate(model.m,prompt,seed,text=>3*relevance(model,scores,words(text).slice(n)),scores);
}
if(require.main===module){
  const [prompt,background,seed]=process.argv.slice(2),m=base.open();
  if(prompt==="--train") console.log(JSON.stringify(fit(m,require("./academy-data-151.cjs").training().docs)));
  else {
    const model=open(m);
    console.log(generate(model,prompt||"stedet",Number(seed||152),background));
    console.log(related(model,(background||"")+" "+(prompt||"stedet")));
  }
}
module.exports={fit,open,profile,related,relevance,generate};

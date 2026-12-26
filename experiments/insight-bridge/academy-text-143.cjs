"use strict";
const old=require("./academy-teacher-142.cjs");
const checkpoint=require("./academy-142.json");
const probe=require("./academy-probe-143.json");
const words=s=>[...new Set(s.normalize("NFC").toLowerCase().match(/\p{L}+/gu)||[])];
function training(){
  const rows=old.bank("varied");
  const kinds=["påstand","dokumenthenvisning","avvist","hypotese","rekkefølge"];
  const forms=[
    ["V stengte fordi det var E","Avisen oppgir E som årsak til stengingen av V",
     "Det er feil å si at V stengte grunnet E","Det er mulig at E rammet V","V stengte i etterkant av E"],
    ["E utløste stengingen av V","Ifølge vakten stengte V som følge av E",
     "Vakten avviser at E utløste stengingen av V","Noen mistenker at E førte til stengingen av V","V stengte rett etter E"],
    ["E var grunnen til at V stengte","Loggen viser at V stengte grunnet E",
     "E hadde ingenting med stengingen av V å gjøre","Vi vet ikke om E førte til at V stengte","Først kom E og så stengte V"]
  ];
  const events=["strømbruddet","vannlekkasjen"];
  for(const venue of ["hallen","kafeen","butikken","parken"])
  for(const a of events)for(const b of events)
  for(const f of forms)for(const g of forms)
  for(const [i,k] of kinds.entries())for(const [j,l] of kinds.entries()){
    const render=(t,e)=>t.replace("V",venue).replace("E",e)+".";
    const x=render(f[i],a),y=render(g[j],b);
    if(x!==y)rows.push({x,y,label:old.teacher(venue,[{event:a,kind:k},{event:b,kind:l}])});
  }
  return rows;
}
// Sum embeddings for shared and unshared words separately. Rare or masked
// words retain their equality relation even if absent from the vocabulary.
function tokens(x,y){
  const a=words(x),b=words(y);
  return [...new Set([...a,...b])].sort().map(t=>[t,Number(a.includes(t)&&b.includes(t))]);
}
function encode(m,pair,mask=()=>false){
  return [0,...pair.map(([t,s])=>1+2*(mask(t)?0:m.vocab.indexOf(t)+1)+s)];
}
function forward(m,ids){
  const h=Array(12).fill(0);
  for(const id of ids)for(let i=0;i<h.length;i++)h[i]+=m.embedding[id][i];
  return old.predict(m,h);
}
function fit(rows){
  let seed=143;
  const rand=()=> (seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296;
  const data=rows.map(({x,y,label})=>[tokens(x,y),label]);
  const vocab=[...new Set(data.flatMap(([p])=>p.map(([t])=>t)))].sort();
  const matrix=(n,d)=>Array.from({length:n},()=>Array.from({length:d},()=>.3*(rand()-.5)));
  const m={vocab,embedding:matrix(3+2*vocab.length,12),b:matrix(4,13),
    a:Array.from({length:12},(_,i)=>Array.from({length:12},(_,j)=>+(i===j)))};
  const counts=old.labels.map((_,i)=>rows.filter(r=>r.label===i).length);
  for(let epoch=0;epoch<18;epoch++){
    for(let i=data.length-1;i>0;i--){
      const j=Math.floor(rand()*(i+1));
      [data[i],data[j]]=[data[j],data[i]];
    }
    for(const [pair,g] of data){
      const ids=encode(m,pair,()=>rand()<.06);
      const {h,p}=forward(m,ids);
      const rate=.012*data.length/(4*counts[g]);
      p[g]-=1;
      for(let i=0;i<12;i++){
        const d=p.reduce((s,t,k)=>s+t*m.b[k][i+1],0)*(1-h[i+1]**2);
        for(const id of ids)m.embedding[id][i]-=rate*d;
      }
      for(let k=0;k<4;k++)for(let j=0;j<13;j++)m.b[k][j]-=rate*p[k]*h[j];
    }
  }
  return m;
}
function classify(m,x,y){return forward(m,encode(m,tokens(x,y)));}
function evaluate(m){
  const results={};
  for(const k of ["new","free","blind","manual"]){
    const rows=k==="manual"?probe.map(([label,x,y])=>({label,x,y})):old.bank(k);
    const matrix=old.labels.map(()=>old.labels.map(()=>0));
    for(const {label,x,y} of rows)matrix[label][classify(m,x,y).answer]++;
    results[k]={previous:old.assess(checkpoint.varied.w,rows,old.varied),matrix,
      correct:matrix.reduce((n,row,i)=>n+row[i],0)};
  }
  return results;
}
if(require.main===module){
  const rows=training(),model=fit(rows);
  const control=evaluate(fit(old.bank("varied")));
  const frozen=JSON.parse(JSON.stringify(model,(_,v)=>typeof v==="number"?+v.toFixed(7):v));
  console.log(JSON.stringify({n:rows.length,model:frozen,results:evaluate(frozen),control}));
}
module.exports={training,fit,classify,evaluate,words};

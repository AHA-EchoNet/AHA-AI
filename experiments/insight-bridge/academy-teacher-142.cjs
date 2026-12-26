"use strict";
const {review}=require("./academy-memory.cjs");
const labels=["samsvar","mulig konflikt","alternativ","usikkert"];
const kinds=["påstand","dokumenthenvisning","avvist","hypotese","rekkefølge"];
function teacher(venue,parts){
  const p=review({venue,parts}).comparisons[0];
  if(!p||p.tentative)return 3;
  return {compatible_polarity:0,conditional_conflict:1,different_propositions:2}[p.relation];
}
function sentence(v,e,k,style){
  const place=v[0].toUpperCase()+v.slice(1);
  const forms=[
   [place+" stengte på grunn av "+e,"Rapporten oppgir at "+v+" stengte på grunn av "+e,
    "Stengingen av "+v+" skyldtes ikke "+e,place+" stengte kanskje på grunn av "+e,place+" stengte etter "+e],
   ["Stengingen av "+v+" skyldtes "+e,"Driftsloggen oppgir at stengingen av "+v+" skyldtes "+e,
    "Liv sier at stengingen av "+v+" ikke skyldtes "+e,"Ada tror at stengingen av "+v+" skyldtes "+e,"Etter "+e+" stengte "+v],
   ["Ola sier at "+v+" stengte på grunn av "+e,"Rapporten oppgir at stengingen av "+v+" skyldtes "+e,
    "Eva skriver at stengingen av "+v+" ikke skyldtes "+e,"Stengingen av "+v+" kan skyldes "+e,"Etter "+e+" stengte "+v],
   [e+" førte til at "+v+" stengte","Ifølge loggen var "+e+" årsaken til stengingen av "+v,
    e+" var ingen årsak til at "+v+" stengte","Muligens førte "+e+" til at "+v+" stengte",e+" kom før stengingen av "+v],
   ["På grunn av "+e+" stengte "+v,"Ifølge rapporten skyldtes stengingen av "+v+" "+e,
    "Ingen stenging av "+v+" skyldtes "+e,"Kanskje var "+e+" årsaken til at "+v+" stengte",e+" skjedde før "+v+" stengte"],
   ["Årsaken til stengingen av "+v+" var "+e,"Loggen sier at "+e+" førte til at "+v+" stengte",
    e+" var ikke grunnen til stengingen av "+v,"Muligens skyldtes stengingen av "+v+" "+e,"Før "+v+" stengte, inntraff "+e],
   [place+" måtte stenge som følge av "+e,"I rapporten står det at "+e+" utløste stengingen av "+v,
    "Det er feil at "+e+" førte til at "+v+" stengte","Det er mulig at "+v+" stengte grunnet "+e,place+" stengte i etterkant av "+e]
  ];
  return forms[style][kinds.indexOf(k)]+".";
}
function bank(split){
  const train=["train","varied"].includes(split),events=train?["strømbruddet","vannlekkasjen"]:["brannalarmen","oppussingen"];
  const venues=train?["hallen","kafeen","butikken","parken"]:["kinoen","klubben"];
  const styles={train:[0,1],varied:[0,1,4,5],new:[2],free:[3],blind:[6]}[split];
  const rows=[];
  for(const v of venues)for(const a of events)for(const b of events)
  for(const k of kinds)for(const l of kinds)for(const i of styles)for(const j of styles){
    const x=sentence(v,a,k,i),y=sentence(v,b,l,j);
    if(x===y)continue;
    rows.push({x,y,label:teacher(v,[{event:a,kind:k},{event:b,kind:l}])});
  }
  return rows;
}
const words=t=>t.toLowerCase().match(/[a-zæøå]+/g)||[];
function features(x,y){
  const a=words(x),b=words(y);
  const flags=s=>["ikke","tror","kanskje","etter","kan","oppgir","skyldtes"].map(w=>+s.includes(w));
  return [1,+b.includes(a.at(-1)),+a.includes(b.at(-1)),...flags(a),...flags(b)];
}
function varied(x,y){
  const a=words(x),b=words(y);
  const cues=s=>["ikke","ingen","tror","kanskje","etter","før","kan","muligens"].map(k=>+s.includes(k));
  return [1,+a.some(t=>/(et|en)$/.test(t)&&b.includes(t)&&t.length>=9),...cues(a),...cues(b)];
}
function predict(w,f){
  const h=[1,...w.a.map(row=>Math.tanh(row.reduce((r,t,j)=>r+t*f[j],0)))];
  const z=w.b.map(row=>row.reduce((r,t,j)=>r+t*h[j],0));
  const ex=z.map(t=>Math.exp(t-Math.max(...z))),sum=ex.reduce((a,b)=>a+b);
  return {h,p:ex.map(t=>t/sum),answer:z.indexOf(Math.max(...z))};
}
function fit(rows,vector){
  let seed=142;
  const rand=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296-.5)*.5;
  const matrix=(n,m)=>Array.from({length:n},()=>Array.from({length:m},rand));
  const w={a:matrix(12,vector("","").length),b:matrix(4,13)};
  const counts=labels.map((_,i)=>rows.filter(r=>r.label===i).length);
  const data=rows.map(r=>[vector(r.x,r.y),r.label]);
  for(let epoch=0;epoch<40;epoch++){
    for(let i=data.length-1;i>0;i--){
      const j=Math.floor((rand()*2+.5)*(i+1));
      [data[i],data[j]]=[data[j],data[i]];
    }
    for(const [f,g] of data){
      const {h,p}=predict(w,f),rate=.018*data.length/(4*counts[g]);
      p[g]-=1;
      for(let i=0;i<12;i++){
        const d=p.reduce((s,t,k)=>s+t*w.b[k][i+1],0)*(1-h[i+1]**2);
        for(let j=0;j<f.length;j++)w.a[i][j]-=rate*d*f[j];
      }
      for(let k=0;k<4;k++)for(let j=0;j<h.length;j++)w.b[k][j]-=rate*p[k]*h[j];
    }
  }
  return w;
}
function assess(w,rows,vector){
  const matrix=labels.map(()=>labels.map(()=>0));
  for(const r of rows)matrix[r.label][predict(w,vector(r.x,r.y)).answer]++;
  return {n:rows.length,correct:matrix.reduce((s,r,i)=>s+r[i],0),matrix};
}
if(require.main===module){
  const output={labels};
  for(const [name,vector] of [["train",features],["varied",varied]]){
    const w=fit(bank(name),vector);
    output[name]={w,results:Object.fromEntries([name,"new","free","blind"].map(k=>[k,assess(w,bank(k),vector)]))};
  }
  console.log(JSON.stringify(output));
}
module.exports={labels,teacher,features,varied,predict,bank,fit,assess};

"use strict";
const words=s=>s.normalize("NFC").toLowerCase().match(/[a-zæøå]+/g)||[];
const sentences=s=>s.split(/[.!?]+/).map(words).filter(w=>w.length);
function random(seed){
  for(let i=0;i<8;i++)seed=(Math.imul(seed,1664525)+1013904223)>>>0;
  return ()=> (seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296;
}
function fit(docs){
  const freq=new Map(),rows=new Map();
  for(const doc of docs)for(const w of words(doc))freq.set(w,(freq.get(w)||0)+1);
  const vocab=["<end>","<unk>","<start>",...[...freq.keys()].filter(w=>freq.get(w)>=2).sort()];
  const ids=new Map(vocab.map((w,i)=>[w,i]));
  const counts=vocab.map(()=>0);
  for(const doc of docs)for(const list of sentences(doc)){
    const h=[2];
    for(const y of [...list.map(w=>ids.get(w)??1),0]){
      counts[y]++;
      for(let i=1;i<=Math.min(4,h.length);i++){
        const key=h.slice(-i).join(".");
        if(!rows.has(key))rows.set(key,new Map());
        const row=rows.get(key);
        row.set(y,(row.get(y)||0)+1);
      }
      h.push(y);
    }
  }
  // Retain only repeated transitions. No stored training sentences or singleton words.
  const kept=[];
  for(const [k,row] of rows){
    const pairs=[...row].filter(([,n])=>n>=2).flat();
    if(pairs.length)kept.push([k,...pairs]);
  }
  return {version:150,documents:docs.length,vocab,counts,rows:kept};
}
function unpack(data){
  if(data.version!==150 || data.counts.length!==data.vocab.length || new Set(data.vocab).size!==data.vocab.length)
    throw Error("Invalid vocabulary");
  const ids=new Map(data.vocab.map((w,i)=>[w,i]));
  const total=data.counts.reduce((a,b)=>a+b,0);
  const rows=new Map(data.rows.map(([k,...r])=>{
    const counts=new Map();let sum=0;
    for(let j=0;j<r.length;j+=2){
      if(!data.vocab[r[j]] || !(r[j+1]>=2))throw Error("Invalid transition");
      counts.set(r[j],r[j+1]);sum+=r[j+1];
    }
    return [k,{counts,sum}];
  }));
  return {...data,ids,rows,total};
}
function distribution(m,h){
  const p=Float64Array.from(m.counts,n=>n/m.total);
  for(let i=1;i<=Math.min(4,h.length);i++){
    const row=m.rows.get(h.slice(-i).join("."));
    if(!row)break;
    const mass=1+row.counts.size*2,den=mass+row.sum;
    for(let j=0;j<p.length;j++)p[j]*=mass/den;
    for(const [id,n] of row.counts)p[id]+=n/den;
  }
  return p;
}
function draw(options,rng){
  let x=rng()*options.reduce((s,[,v])=>s+v,0);
  for(const [a,w] of options)if((x-=w)<0)return a;
  return options.at(-1)[0];
}
const format=list=>list[0][0].toUpperCase()+list.join(" ").slice(1)+".";
function free(m,prompt,seed){
  const list=words(prompt);
  if(list.length>10)throw Error("Use at most ten prompt words");
  const h=[2,...list.map(w=>m.ids.get(w)??1)],rng=random(seed);
  while(list.length<24){
    const p=distribution(m,h),choices=[];
    for(let j=0;j<p.length;j++){
      if(j===1||j===2||j===0&&list.length<6||j>0&&m.vocab[j].length===1&&![ "i","å"].includes(m.vocab[j]))continue;
      if(h.at(-1)===j)continue;
      const recent=h.slice(-16).includes(j)&&m.vocab[j].length>=4;
      choices.push([j,p[j]**1.25*(recent ? .08 : 1)]);
    }
    const id=draw(choices,rng);
    if(id===0)return {text:format(list),ended:true};
    h.push(id);list.push(m.vocab[id]);
  }
  return {text:format(list),ended:false};
}
// Explicit editorial constraints for fictional place sketches.
const topics={
  handel:[["torget","havnen","tollboden"],["handel","sjøfart","kysttrafikk"],["byen","kystbyen","regionen"]],
  jernbane:[["stasjonen","banestasjonen"],["jernbane","transport","ferdsel"],["byen","tettstedet","regionen"]],
  kultur:[["kinoen","museet","salen"],["film","kunst","kultur"],["byen","området","tettstedet"]],
  historie:[["klosteret","kirken","kirkegården"],["religion","kirkeliv","fellesskap"],["byen","området","dalen"]]
};
function guided(m,topic,seed){
  if(!Object.hasOwn(topics,topic))throw Error("Unknown topic");
  const rng=random(seed),history=[],cache=new Map();
  function score(list){
    const h=[2];let value=0;
    for(const w of [...list,"<end>"]){
      const id=m.ids.get(w);
      if(id===undefined)return -Infinity;
      const key=h.slice(-4).join(".");
      if(!cache.has(key))cache.set(key,distribution(m,h));
      value+=Math.log(cache.get(key)[id]);h.push(id);
    }
    return value/(list.length+1);
  }
  function choose(strings){
    const options=strings.map(s=>[s,score(words(s))]).filter(x=>Number.isFinite(x[1]));
    if(!options.length)throw Error("No supported completion");
    const best=Math.max(...options.map(x=>x[1]));
    const text=draw(options.map(([s,v])=>[s,Math.exp((v-best)*1.4)]),rng);
    history.push(format(words(text)));
    return text;
  }
  const [places,subjects,areas]=topics[topic];
  const layouts=[];
  for(const place of places)for(const near of ["parken","broen","elva","plassen","fjorden","veien"]){
    layouts.push(place+" ligger like ved "+near+" i sentrum","like ved "+near+" ligger "+place,
      place+" ligger mellom "+near+" og sentrum");
  }
  const first=choose(layouts);
  const place=places.find(p=>words(first).includes(p));
  const links=[];
  for(const x of subjects)for(const area of areas){
    links.push("stedet har en lang historie knyttet til "+x+" i "+area,
      "her var "+x+" en viktig del av livet i "+area,
      place+" forteller om "+x+" i "+area);
  }
  const second=choose(links),area=areas.find(a=>words(second).includes(a));
  choose(["i dag er "+place+" en del av det historiske miljøet i "+area,
    "i dag er "+place+" en viktig del av "+area,
    "historien om "+place+" er også en del av historien om "+area,
    "i dag er "+place+" en møteplass for folk i "+area]);
  return history;
}
if(require.main===module){
  const [arg,seed]=process.argv.slice(2);
  if(arg==="--train")console.log(JSON.stringify(fit(require("./academy-data-148.cjs").load().train)));
  else {
    const m=unpack(require("./academy-150.json"));
    console.log(Object.hasOwn(topics,arg)?guided(m,arg,Number(seed||150)).join(" "):free(m,arg||"her",Number(seed||150)).text);
  }
}
module.exports={fit,unpack,distribution,free,guided,topics,words,sentences};

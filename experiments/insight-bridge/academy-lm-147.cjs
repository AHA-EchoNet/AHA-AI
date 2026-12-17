"use strict";
const original=require("./academy-corpus-146.json");
const corpus=[...original,...require("./academy-corpus-147.json")].map(x=>({...x}));
const old=require("./academy-lm-146.cjs");
const baseline=require("./academy-146.json").model;
const aha=require("./academy-sources-144.json")[1].lines;
const alphabet=" abcdefghijklmnopqrstuvwxyzæøå.,?!-0123456789";
const N=alphabet.length,D=24,K=12;
const encode=s=>Array.from(s.normalize("NFC").toLowerCase().replace(/\s+/g," "),c=>Math.max(0,alphabet.indexOf(c)));
const root=process.env.HISTORY_GO_ROOT;
if(root)for(const x of corpus){
  const raw=require("node:fs").readFileSync(require("node:path").join(root,x.path));
  const hash=require("node:crypto").createHash("sha1").update("blob "+raw.length+"\0").update(raw).digest("hex");
  if(hash!==x.sha)throw Error("Source mismatch: "+x.path);
  x.desc=JSON.parse(raw).desc;
}
const train=!root?[]:[...aha,...corpus.filter(x=>!x.test).map(x=>x.desc)].map(encode);
const test=!root?[]:corpus.filter(x=>x.test).map(x=>encode(x.desc));
function init(){
  let seed=147;
  return Array.from({length:(K+1)*N},()=>Array.from({length:D},()=>{
    seed=(Math.imul(seed,1664525)+1013904223)>>>0;
    return (seed/4294967296-.5)*.2;
  }));
}
function step(w,s,i,rate=0){
  const h=new Float64Array(D),p=new Float64Array(N);
  for(let j=0;j<K;j++){
    const v=w[N*j+s[i-j-1]];
    for(let d=0;d<D;d++)h[d]+=v[d];
  }
  for(let d=0;d<D;d++)h[d]=Math.tanh(h[d]);
  let total=0;
  for(let k=0;k<N;k++){
    const v=w[K*N+k];
    let z=0;
    for(let d=0;d<D;d++)z+=v[d]*h[d];
    total+=p[k]=Math.exp(z);
  }
  for(let k=0;k<N;k++)p[k]/=total;
  if(rate){
    const dh=new Float64Array(D);
    for(let k=0;k<N;k++){
      const v=w[K*N+k],a=rate*(Number(k===s[i])-p[k]);
      for(let d=0;d<D;d++){dh[d]+=a*v[d];v[d]+=a*h[d];}
    }
    for(let j=0;j<K;j++){
      const v=w[N*j+s[i-j-1]];
      for(let d=0;d<D;d++)v[d]+=dh[d]*(1-h[d]*h[d]);
    }
  }
  return p;
}
function score(w,docs=test){
  let loss=0,n=0,hits=0;
  for(const s of docs)for(let i=K;i<s.length;i++){
    const p=step(w,s,i);
    loss-=Math.log2(p[s[i]]);
    hits+=Number(p.indexOf(Math.max(...p))===s[i]);n++;
  }
  return {n,bits:+(loss/n).toFixed(4),hits};
}
function fit(){
  if(!root)throw Error("Set HISTORY_GO_ROOT to the pinned History-Go checkout");
  const w=init();
  for(let e=0;e<8;e++){
    for(const s of train)for(let i=K;i<s.length;i++)step(w,s,i,.016/(1+e*.18));
  }
  const bytes=Buffer.alloc(w.length*D*2);
  w.flat().forEach((v,i)=>bytes.writeInt16LE(Math.round(v*8192),i*2));
  const weights=bytes.toString("base64");
  return {weights,metrics:evaluate(unpack(weights))};
}
function unpack(weights){
  const b=Buffer.from(weights,"base64");
  if(b.length!==(K+1)*N*D*2)throw Error("Invalid checkpoint size");
  return Array.from({length:(K+1)*N},(_,i)=>Array.from({length:D},(_,j)=>b.readInt16LE(2*(i*D+j))/8192));
}
function evaluate(model){
  if(!root)throw Error("Missing HISTORY_GO_ROOT");
  const compare=docs=>({previous:old.score(baseline,docs.map(s=>s.slice(K-5))),current:score(model,docs)});
  const vocabulary=new Set(train.flatMap(s=>s.map(i=>alphabet[i]).join("").match(/[a-zæøå]+/g)||[]));
  function sample(fn,w){
    let seed=147;
    const random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
    const words=fn(w,"historien om ",10000,random).match(/[a-zæøå]{3,}/g)||[];
    return {words:words.length,known:words.filter(t=>vocabulary.has(t)).length};
  }
  return {original:compare(old.test),extra:compare(test.slice(old.test.length)),
    previousSample:sample(old.generate,baseline),sample:sample(generate,model)};
}
function generate(model,prompt,count=100,random=Math.random){
  const s=Array(K).fill(0).concat(encode(prompt));
  let out="";
  for(let i=0;i<count;i++){
    const p=step(model,s,s.length);
    let r=random(),k=0;
    while(k<N-1&&(r-=p[k])>0)k++;
    s.push(k);out+=alphabet[k];
  }
  return out;
}
if(require.main===module){
  if(process.argv[2])console.log(generate(unpack(require("./academy-147.json").weights),process.argv[2]));
  else console.log(JSON.stringify(fit()));
}
module.exports={score,step,fit,unpack,evaluate,generate,train,test};

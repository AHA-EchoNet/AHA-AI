"use strict";
const corpus=require("./academy-corpus-146.json");
const aha=require("./academy-sources-144.json")[1].lines;
const alphabet=" abcdefghijklmnopqrstuvwxyzæøå.,?!-0123456789";
const N=alphabet.length,D=16,K=5;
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
  let seed=146;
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
  const w=init(),before=score(w);
  let early;
  for(let e=0;e<10;e++){
    for(const s of train)for(let i=K;i<s.length;i++)step(w,s,i,.035/(1+e*.12));
    if(!e)early=score(w);
  }
  const model=w.map(r=>r.map(v=>+v.toFixed(5)));
  return {model,before,early,after:score(model),training:score(model,train)};
}
function generate(model,prompt,count=100,random=Math.random){
  const s=encode("     "+prompt);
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
  if(process.argv[2])console.log(generate(require("./academy-146.json").model,process.argv[2]));
  else console.log(JSON.stringify(fit()));
}
module.exports={fit,score,generate,train,test};

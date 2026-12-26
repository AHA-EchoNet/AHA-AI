"use strict";
const {words}=require("./academy-lm-150.cjs"),previous=require("./academy-lm-155.cjs");
const subjects=new Set("jeg du hun han vi dere de man".split(" "));
function types(w,classify){
  const raw=w.map(classify);
  return w.map((t,i)=>{
    const a=w[i-1],b=w[i+1],r=raw[i];
    if(t.endsWith("er")&&t.length>=4&&/[XNV]/.test(r)){
      if(raw[i-1]==="D"||["mine","dine","sine","våre","deres"].includes(a))return "N";
      if(subjects.has(a)||(["her","nå","derfor"].includes(a)&&subjects.has(b)))return "V";
      if(raw[i-1]==="P"&&raw[i+1]!=="R")return "N";
    }
    return r;
  }).join("");
}
function score(w,t){
  let s=0;
  if(/^A[VMH](?:P|I|C)/.test(t))s-=4;
  if(/^A[VMH](?:R|D|N)/.test(t))s+=1;
  if(/^[NXRA][VMH]/.test(t)&&!/[SC]/.test(t.slice(2))&&/[VMH]/.test(t.slice(2)))s-=4;
  if(/(?:V[VMH]|[PMD][VMH]|[IM]N|NNN|P[PS]|D[DP])/.test(t))s-=3;
  if(/(?:P|I|D|S|M|H|C|J)$/.test(t))s-=4;
  if(w.slice(1).includes(w[0]))s-=1;
  return s;
}
function generate(g,prompt,seed=156,bg="",lex,data){
  return previous.generate(g,prompt,seed,bg,lex,data,{types,score});
}
function analyze(g,text,lex=require("./academy-155.json")){
  const w=words(text),raw=w.map(t=>previous.role(g,lex,t)),labels=types(w,t=>previous.role(g,lex,t));
  return w.map((word,i)=>({word,base:raw[i],role:labels[i]}));
}
if(require.main===module){
  const g=require("./academy-lm-152.cjs").open(require("./academy-lm-151.cjs").open());
  console.log(generate(g,process.argv[2]||"stedet",156,process.argv[3]||"kirken kirkegård prest"));
}
module.exports={generate,analyze};

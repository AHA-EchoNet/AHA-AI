"use strict";
const alphabet=" abcdefghijklmnopqrstuvwxyzæøå.,?!-0123456789",K=32,E=12,H=64,N=alphabet.length;
function open(d=require("./academy-160.json")){
 if(d.version!==160||d.alphabet!==alphabet||d.context!==K||d.embedding!==E||d.hidden!==H)throw Error("Incompatible checkpoint");
 const [emb,w,b,v,c]=d.weights;
 const vec=(a,l)=>Array.isArray(a)&&a.length===l&&a.every(Number.isFinite);
 const mat=(a,r,k)=>Array.isArray(a)&&a.length===r&&a.every(row=>vec(row,k));
 if(!mat(emb,N,E)||!mat(w,K*E,H)||!vec(b,H)||!mat(v,H,N)||!vec(c,N))throw Error("Invalid weights");
 return d.weights;
}
function predict(a,context){
 const [emb,w,b,v,c]=a,ids=Array.from(context.toLowerCase().slice(-K).padStart(K),t=>Math.max(0,alphabet.indexOf(t)));
 const h=b.slice();
 for(let i=0;i<K;i++)for(let j=0;j<E;j++)for(let k=0;k<H;k++)h[k]+=emb[ids[i]][j]*w[i*E+j][k];
 for(let k=0;k<H;k++)h[k]=Math.tanh(h[k]);
 const p=c.slice();
 for(let k=0;k<H;k++)for(let i=0;i<N;i++)p[i]+=h[k]*v[k][i];
 const max=Math.max(...p);let sum=0;
 for(let i=0;i<N;i++)sum+=p[i]=Math.exp(p[i]-max);
 return p.map(x=>x/sum);
}
function generate(a,prompt,seed=160,count=160,temp=.8){
 if(!Number.isSafeInteger(seed)||!Number.isInteger(count)||count<0||count>2000||!Number.isFinite(temp)||temp<=0)throw Error("Invalid generation options");
 let text=prompt;
 for(let i=0;i<count;i++){
   const p=predict(a,text).map(v=>v**(1/temp));
   let r=((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)*p.reduce((x,y)=>x+y,0),k=0;
   while(k<N-1&&(r-=p[k])>0)k++;
   text+=alphabet[k];
 }
 return text;
}
if(require.main===module)console.log(generate(open(),process.argv[2]||"historien om "));
module.exports={open,predict,generate};

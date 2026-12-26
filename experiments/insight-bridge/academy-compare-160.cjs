"use strict";
const {test,meta}=require("./academy-corpus-159.cjs").collect();
const old=require("./academy-lm-147.cjs"),w=old.unpack(require("./academy-147.json").weights);
const m=require("./academy-lm-148.cjs"),model=m.unpack(require("./academy-148.json"));
const {alphabet}=require("./academy-data-148.cjs");
const rows={v147:{bits:0,hits:0},v148:{bits:0,hits:0},v148neural:{bits:0,hits:0}};
let n=0;
for(const t of test){
 const s=Array(12).fill(0).concat(Array.from(t,c=>Math.max(0,alphabet.indexOf(c))));
 for(let i=0;i<t.length;i++){
   const ctx=t.slice(Math.max(0,i-32),i),y=s[12+i];
   const ps=[old.step(w,s,12+i),m.predict(model,ctx),m.predict(model,ctx,true)];
   Object.values(rows).forEach((r,j)=>{const p=ps[j];r.bits-=Math.log2(p[y]);r.hits+=Number(p.indexOf(Math.max(...p))===y)});
   n++;
 }
}
for(const r of Object.values(rows)){r.bits=+(r.bits/n).toFixed(6);r.accuracy=+(r.hits/n).toFixed(6)}
console.log(JSON.stringify({n,testDigest:meta.testDigest,...rows},null,2));

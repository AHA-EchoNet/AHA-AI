"use strict";
const {revise}=require("./academy-lm-149.cjs");
const {transition}=require("./academy-order-149.cjs");

// Explicit opt-in only. Keep the supplied opening fixed. Every other sentence
// occurs once, so all paths include the same target sentences and lengths.
function propose(sentences,score=transition){
  if(!Array.isArray(sentences) || sentences.length<2 || sentences.length>8 ||
     sentences.some(s=>typeof s!=="string" || !s.trim() || s.length>1000 || !/[.!?]$/.test(s)))
    throw Error("Supply 2–8 complete sentences of at most 1000 characters each");
  const n=sentences.length;
  const edges=sentences.map((a,i)=>sentences.map((b,j)=>i===j || j===0?0:score(a,b)));
  const original=sentences.slice(1).reduce((s,_,i)=>s+edges[i][i+1],0);
  let best=original, order=sentences.map((_,i)=>i);
  function walk(path,remaining,value){
    if(!remaining.length && value>best+1e-9){best=value; order=path;}
    for(const i of remaining)
      walk([...path,i],remaining.filter(j=>j!==i),value+edges[path.at(-1)][i]);
  }
  walk([0],order.slice(1),0);
  return {order,proposal:order.map(i=>sentences[i]),gain:best-original};
}
if(require.main===module){
  const args=process.argv.slice(2);
  if(args[0]==="--order") console.log(JSON.stringify(propose(args.slice(1)),null,2));
  else console.log(revise(args.join(" ")));
}
module.exports={propose};

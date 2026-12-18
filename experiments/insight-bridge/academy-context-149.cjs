"use strict";
const {normalize,alphabet}=require("./academy-data-148.cjs");
const lm=require("./academy-lm-148.cjs");
let base;
function pairs(docs) {
  return docs.map(t=>t.split(/(?<=[.!?]) +/)).filter(([a,b])=>a.length>=32 && b?.length>=25)
    .map(([a,b])=>[a,b]);
}
function shared(a,b) {
  const left=new Set(a), right=new Set(b);
  let n=0;
  for(const w of right) n+=Number(left.has(w));
  return n/Math.sqrt(Math.max(1,left.size*right.size));
}
function fragments(words) {
  return words.flatMap(word=>Array.from({length:word.length-3},(_,i)=>word.slice(i,i+4)));
}
function characterGain(a,b) {
  base??=lm.unpack(require("./academy-148.json"));
  let ctx=a+" ",score=0;
  for(const c of b.slice(0,lm.K)){
    score+=Math.log2(lm.predict(base,ctx)[alphabet.indexOf(c)]);
    ctx+=c;
  }
  return score;
}
function lexical(a,b) {
  const words=t=>t.match(/[a-zæøå]{4,}/g)||[];
  const years=t=>(t.match(/\b[12][0-9]{3}\b/g)||[]).map(Number);
  const x=words(a),y=words(b),u=years(a),v=years(b);
  const distance=u.length && v.length?Math.min(...u.flatMap(i=>v.map(j=>Math.abs(i-j)))):Infinity;
  return [shared(x,y),shared(fragments(x),fragments(y)),
    shared(x.map(s=>s.slice(0,5)),y.map(s=>s.slice(0,5))),Math.exp(-distance/50),
    Number(x[0]!==undefined && b.includes(x[0]))];
}
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
function fitContext(docs) {
  const examples=pairs(docs);
  if(examples.length<2) throw Error("Need at least two source documents");
  const rows=[];
  for(let i=0;i<examples.length;i++){
    const [a,b]=examples[i];
    for(const target of [b.slice(0,24),b]){
      const pos=lexical(a,target);
      for(const step of [1,17,73]){
        const other=examples[(i+step)%examples.length][0];
        if(other===a) continue;
        const neg=lexical(other,target);
        rows.push(pos.map((x,j)=>x-neg[j]));
      }
    }
  }
  const weights=Array(5).fill(0);
  for(let e=0;e<60;e++) for(const row of rows){
    const scale=1/(1+Math.exp(dot(weights,row)));
    for(let i=0;i<weights.length;i++)
      weights[i]+=.035/(1+e/20)*(scale*row[i]-.001*weights[i]);
  }
  return {documents:examples.length,contrasts:rows.length,weights:weights.map(x=>+x.toFixed(8))};
}
function linkScore(previous,next,model=require("./academy-context-149.json")) {
  return dot(model.weights,lexical(normalize(previous),normalize(next)));
}
// Which of two histories fits a single continuation? Identical lexical
// scores fall back to the frozen character model, never to candidate position.
function compareHistory(left,right,next,model=require("./academy-context-149.json")){
  return comparePrepared(normalize(left),normalize(right),normalize(next),model);
}
// Documents are already normalized by the frozen 14.8 loader. A second
// normalization would collapse spaces that replaced punctuation.
function comparePrepared(left,right,target,model){
  const margin=dot(model.weights,lexical(left,target))-dot(model.weights,lexical(right,target));
  const delta=characterGain(left,target)-characterGain(right,target);
  return {baseline:Math.sign(delta),choice:Math.sign(margin||delta),fallback:margin===0};
}
function benchmark(docs,model=require("./academy-context-149.json")){
  const examples=pairs(docs);
  const result={};
  for(const mode of ["prefix","full"]){
    const totals={n:examples.length,base:0,ranked:0,ties:0};
    examples.forEach(([a,b],i)=>{
      const target=mode==="prefix"?b.slice(0,24):b;
      const other=examples[(i+1)%examples.length][0];
      const result=comparePrepared(a,other,target,model);
      totals.base+=Number(result.baseline>0);
      totals.ranked+=Number(result.choice>0);
      totals.ties+=Number(result.fallback);
    });
    result[mode]=totals;
  }
  return result;
}
if(require.main===module){
  const {train,...sets}=require("./academy-data-148.cjs").load();
  if(process.argv[2]==="--train") console.log(JSON.stringify(fitContext(train),null,2));
  else console.log(JSON.stringify(benchmark(Object.values(sets).flat()),null,2));
}
module.exports={compareHistory,pairs,lexical,characterGain,fitContext,benchmark,linkScore};

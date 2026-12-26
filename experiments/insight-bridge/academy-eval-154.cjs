"use strict";
const {words,sentences}=require("./academy-lm-150.cjs"),base=require("./academy-lm-151.cjs");
const ctx=require("./academy-lm-152.cjs"),old=require("./academy-lm-153.cjs"),lm=require("./academy-lm-154.cjs");
const {topics}=require("./academy-eval-152.cjs");
const {syntax,training}=require("./academy-structure-154.cjs");
function order(){
  const extra=require("./academy-holdout-149.cjs").collect();
  if(extra.digest!==require("./academy-holdout-149.json").digest)throw Error("Sources changed");
  const train=new Set(training().docs.flatMap(sentences).map(w=>w.join(" ")));
  const data=require("./academy-154.json"),result={n:0,original:0,tied:0,swapped:0};
  // Fixed perturbation, independent of the model's word categories.
  for(const doc of extra.strict){
    const w=sentences(doc).find(s=>s.length>=7&&!train.has(s.join(" "))&&s[1]!==s[2]);
    if(!w)continue;
    const other=w.slice();[other[1],other[2]]=[w[2],w[1]];
    const d=syntax(data,w)-syntax(data,other);
    result.n++;result[d>0?"original":d<0?"swapped":"tied"]++;
  }
  return result;
}
function evaluate(){
  const g=ctx.open(base.open()),result={order:order()};
  for(const [group,prompts,first,n] of [["dev",["stedet"],152,20],["transfer",["parken","museet","huset"],601,10]]){
    result[group]={};
    for(const [name,m] of [["v153",old],["v154",lm]]){
      const r={attempts:0,complete:0,first:0,both:0,mixed:0,flags:0,distinct:0},unique=new Set();
      for(const p of prompts)for(const [bg,rx] of topics)for(let seed=first;seed<first+n;seed++){
        r.attempts++;
        const lines=m.generate(g,p,seed,bg).lines;
        if(lines?.length!==2)continue;
        r.complete++;unique.add(lines.join(" "));
        const tokens=lines.map(s=>words(s).slice(1)),hit=w=>w.some(t=>rx.test(t));
        r.first+=Number(hit(tokens[0]));r.both+=Number(tokens.every(hit));
        r.mixed+=Number(hit(tokens.flat())&&topics.some(([,other])=>other!==rx&&tokens.flat().some(t=>other.test(t))));
        r.flags+=Number(lines.some(t=>old.faults(words(t))>0));
      }
      r.distinct=unique.size;result[group][name]=r;
    }
  }
  return result;
}
if(require.main===module)console.log(JSON.stringify(evaluate(),null,2));
module.exports={evaluate};

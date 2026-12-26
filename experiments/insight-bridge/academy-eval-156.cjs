"use strict";
const {words,sentences}=require("./academy-lm-150.cjs"),base=require("./academy-lm-151.cjs");
const ctx=require("./academy-lm-152.cjs"),old=require("./academy-lm-153.cjs"),lm=require("./academy-lm-155.cjs");
const {topics}=require("./academy-eval-152.cjs");
function evaluate(){
  const g=ctx.open(base.open()),result={};
  for(const [group,prompts,first,n] of [["dev",["stedet"],152,20],["transfer",["parken","museet","huset"],601,10]]){
    result[group]={};
    for(const [name,m] of [["v155",lm],["v156",require("./academy-lm-156.cjs")]]){
      const r={attempts:0,complete:0,first:0,both:0,mixed:0,links:0,flags:0,distinct:0},unique=new Set();
      for(const p of prompts)for(const [bg,rx] of topics)for(let seed=first;seed<first+n;seed++){
        r.attempts++;
        const lines=m.generate(g,p,seed,bg).lines;
        if(lines?.length!==2)continue;
        r.complete++;unique.add(lines.join(" "));
        const tokens=lines.map(s=>words(s).slice(1)),hit=w=>w.some(t=>rx.test(t));
        r.first+=Number(hit(tokens[0]));r.both+=Number(tokens.every(hit));
        r.mixed+=Number(hit(tokens.flat())&&topics.some(([,other])=>other!==rx&&tokens.flat().some(t=>other.test(t))));
        r.links+=Number(tokens[0].some(a=>tokens[1].some(b=>g.graph.get(g.m.ids.get(a))?.has(g.m.ids.get(b)))));
        r.flags+=Number(lines.some(t=>old.faults(words(t))>0));
      }
      r.distinct=unique.size;result[group][name]=r;
    }
  }
  return result;
}
if(require.main===module)console.log(JSON.stringify(evaluate(),null,2));
module.exports={evaluate};

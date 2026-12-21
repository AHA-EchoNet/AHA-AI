"use strict";
const {words}=require("./academy-lm-150.cjs"),base=require("./academy-lm-151.cjs");
const ctx=require("./academy-lm-152.cjs"),lm=require("./academy-lm-153.cjs");
const {topics}=require("./academy-eval-152.cjs");
function evaluate(){
  const g=ctx.open(base.open());
  const result={};
  for(const mode of ["previous","current","guided"]){
    const r={attempts:0,complete:0,first:0,both:0,mixed:0,flags:0,distinct:0};
    const unique=new Set();
    for(const [bg,rx] of topics)for(let seed=152;seed<172;seed++){
      r.attempts++;
      const lines=mode==="previous"?["stedet","her"].map((p,i)=>ctx.generate(g,p,seed+i,bg).text):
        mode==="current"?lm.generate(g,"stedet",seed,bg).lines:lm.guided(g,bg,seed).lines;
      if(lines?.length!==2||!lines.every(Boolean))continue;
      r.complete++;unique.add(lines.join(" "));
      const tokens=lines.map(words),hit=w=>w.some(t=>rx.test(t));
      r.first+=Number(hit(tokens[0]));
      r.both+=Number(tokens.every(hit));
      r.mixed+=Number(hit(tokens.flat())&&topics.some(([,other])=>other!==rx&&tokens.flat().some(t=>other.test(t))));
      r.flags+=Number(tokens.some(w=>lm.faults(w)>0));
    }
    r.distinct=unique.size;result[mode]=r;
  }
  return result;
}
if(require.main===module)console.log(JSON.stringify(evaluate(),null,2));
module.exports={evaluate};

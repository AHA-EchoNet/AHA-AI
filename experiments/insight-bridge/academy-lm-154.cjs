"use strict";
const {words}=require("./academy-lm-150.cjs");
const base=require("./academy-lm-151.cjs"),ctx=require("./academy-lm-152.cjs");
const {faults}=require("./academy-lm-153.cjs");
const {tag,syntax}=require("./academy-structure-154.cjs");
function line(g,data,prompt,seed,bg,previous="",adjust=null){
  const start=words(prompt),prior=new Set(words(previous));
  const terms=words(bg+" "+prompt).slice(-32);
  const focus=ctx.profile(g,words(bg).slice(-(32-start.length)).join(" "));
  for(const t of terms){
    const id=g.m.ids.get(t);
    if(g.graph.has(id)&&!start.includes(t))focus.set(id,1);
  }
  const weights=new Map(focus);
  for(const [id,v] of ctx.profile(g,previous))if(weights.has(id))weights.set(id,weights.get(id)+.5*v);
  for(const t of prior){
    const id=g.m.ids.get(t);
    if(weights.has(id))weights.set(id,.85*weights.get(id));
  }
  const draw=s=>base.generate(g.m,prompt,s,text=>{
    const w=words(text),tags=w.map(tag).join("");
    let score=2.7*syntax(data,w)-3*faults(w)-.22*Math.abs(w.length-8);
    if(start.length===1&&!/[VMH]/.test(tags[1]))score-=2;
    if(/[VMH][VMH]|[PMHDSCI]$|XXXX/.test(tags))score-=3;
    if(/^her /.test(w.join(" "))&&/^[A][VMH][PC]/.test(tags))score-=2;
    let best=0;
    for(const t of w.slice(start.length)){
      const id=g.m.ids.get(t);
      const match=t.length>=3&&terms.some(c=>c.slice(0,4)===t.slice(0,4));
      if(match){best=13;score+=1.5}
      else if(focus.has(id)){best=Math.max(best,4+2*focus.get(id));score+=1.25}
      else if(focus.size&&g.graph.has(id))score-=.8;
      if(prior.has(t)&&g.graph.has(id))score-=.6;
    }
    return score+best+(adjust?adjust(w):0);
  },weights);
  const a=draw(seed),b=draw(seed+7919);
  return !a.text||(b.text&&b.score>a.score)?b:a;
}
function generate(g,prompt,seed=154,bg="",data=require("./academy-154.json")){
  if(data.version!==154||data.documents-data.added!==g.m.documents)throw Error("Incompatible model");
  const first=line(g,data,prompt,seed,bg);
  if(!first.text)return first;
  const second=line(g,data,"her",seed+1,bg,first.text);
  const lines=[first.text,second.text].filter(Boolean);
  return {lines,text:lines.join(" ")};
}
if(require.main===module){
  const [p,b,s]=process.argv.slice(2);
  console.log(generate(ctx.open(base.open()),p||"stedet",Number(s||154),b));
}
module.exports={generate,line};

"use strict";
const {words}=require("./academy-lm-150.cjs"),ctx=require("./academy-lm-152.cjs"),base=require("./academy-lm-154.cjs"),v155=require("./academy-lm-155.cjs"),grammar=require("./academy-grammar-157.cjs");
function generate(g,prompt,seed=158,topic="",data=require("./academy-154.json")){
  const first=v155.generate(g,prompt,seed,topic);
  if(!first.lines)return {...first,requiresReview:true,status:"incomplete"};
  const lines=first.lines.slice();
  if(lines.length===2){
    const prev=lines.join(" "),known=new Set(words(prev)),focus=ctx.profile(g,topic),stems=words(topic).filter(t=>t.length>=4).map(t=>t.slice(0,4));
    const linked=ctx.profile(g,lines[1]);
    const candidates=["her","stedet","området"].map((start,i)=>base.line(g,data,start,seed+2+i*1009,topic,prev,w=>{
      const added=w.slice(1).filter(t=>!known.has(t));
      const relevance=added.reduce((s,t)=>s+Math.min(1,focus.get(g.m.ids.get(t))||0),0);
      const bridge=added.some(t=>linked.has(g.m.ids.get(t)));
      return 3*Number(bridge)+Math.min(4,relevance)+3*Number(w.some(t=>stems.includes(t.slice(0,4))))-5*grammar.inspect(g,w.join(" ")).flags.length;
    })).filter(r=>r.text&&!lines.includes(r.text)&&grammar.inspect(g,r.text).flags.length===0);
    candidates.sort((a,b)=>b.score-a.score);
    if(candidates.length)lines.push(candidates[0].text);
  }
  return {lines,text:lines.join(" "),requiresReview:true,status:lines.length===3?"draft":"incomplete"};
}
module.exports={generate};

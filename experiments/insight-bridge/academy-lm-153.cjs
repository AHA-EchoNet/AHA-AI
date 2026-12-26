"use strict";
const {words}=require("./academy-lm-150.cjs");
const base=require("./academy-lm-151.cjs");
const ctx=require("./academy-lm-152.cjs");
const preps=new Set("i på av fra med ved til under over mellom gjennom uten".split(" "));
const verbs=new Set("er var ble blir har hadde ligger lå står sto viser gir knytter forteller rommer åpnet fikk kan skal må fører binder danner finnes fungerer brukes gjør gjorde kom heter kalles hører regnes framstår preger forbinder følger omfatter vokste startet markerer spiller utgjør vitner tilhører representerer minner ser knyttes finner møtes går gikk hang".split(" "));
function faults(w){
  let errors=0;
  for(let i=0;i<w.length;i++){
    const a=w[i-1],b=w[i];
    if(preps.has(a)&&(preps.has(b)||verbs.has(b)))errors++;
    if(["en","et","ei"].includes(a)&&(preps.has(b)||verbs.has(b)))errors++;
    if(["som","og","men","at"].includes(a)&&["som","og","men","at"].includes(b))errors++;
    if(["viser","forteller","er","var","ligger"].includes(a)&&verbs.has(b))errors++;
    if(b==="hvordan"&&!w.slice(i+1).some(t=>verbs.has(t)))errors++;
  }
  return errors;
}
function line(g,prompt,seed,background,previous=""){
  const {m,graph}=g,start=words(prompt),history=words(previous);
  const context=words(background+" "+prompt).slice(-32);
  const focus=ctx.profile(g,context.join(" "));
  for(const word of context){
    const id=m.ids.get(word);
    if(graph.has(id)&&!start.includes(word))focus.set(id,1);
  }
  const weights=new Map(focus);
  const prior=new Set(history);
  for(const [id,v] of ctx.profile(g,previous).entries()){
    if(focus.has(id))weights.set(id,v*.5+focus.get(id));
  }
  for(const t of prior)if(weights.has(m.ids.get(t)))weights.set(m.ids.get(t),.85*weights.get(m.ids.get(t)));
  return base.generate(m,prompt,seed,text=>{
    const w=words(text),tail=w.slice(start.length);
    let score=-2.6*faults(w)-.09*Math.abs(w.length-9);
    if(start.length===1&&!verbs.has(w[1]))score-=.5;
    let hit=false;
    for(const t of tail){
      const id=m.ids.get(t);
      if(focus.has(id)){score+=2.3*Math.min(1,weights.get(id))+(context.includes(t)?1.5:0);hit=true}
      else if(focus.size&&graph.has(id))score-=.7;
      if(t.length>=3&&context.some(c=>c.length>=3&&c.slice(0,4)===t.slice(0,4)))score+=4;
      if(prior.has(t)&&graph.has(id))score-=.45;
    }
    return score+(hit?2:0);
  },weights);
}
function generate(g,prompt,seed=153,background=""){
  const first=line(g,prompt,seed,background);
  if(!first.text)return first;
  const second=line(g,"her",seed+1,background,first.text);
  return {text:first.text+(second.text?" "+second.text:""),lines:second.text?[first.text,second.text]:[first.text]};
}
function guided(g,background,seed=153,data=require("./academy-153.json")){
  if(data.documents!==g.m.documents||data.version!==153)throw Error("Pair model mismatch");
  const terms=words(background).slice(-32),scores=ctx.profile(g,terms.join(" "));
  const rank=t=>terms.includes(t)?1.3:(scores.get(g.m.ids.get(t))||0);
  const pool=[];
  for(const [a,b,n] of data.pairs){
    if(!rank(a)||!rank(b))continue;
    pool.push({a,b,n,score:rank(a)+rank(b)+.1*Math.log(n)});
  }
  if(!pool.length)return {reason:"no-pair"};
  pool.sort((x,y)=>y.score-x.score);
  const choices=pool.filter(x=>x.score>=.85*pool[0].score).slice(0,4);
  const {a,b,n}=choices[(seed>>>0)%choices.length];
  const pair=a+" og "+b;
  const lines=[
    ["La oss se nærmere på "+pair+".","Hvordan hang de to sammen på dette stedet?"],
    ["Vi kan begynne med "+pair+".","Hva forteller kildene om forholdet mellom dem?"],
    ["Her skal vi undersøke "+pair+".","Hvilke spor etter dem kan vi finne i dag?"]
  ][(seed>>>0)%3];
  return {lines,text:lines.join(" "),pair,documents:n};
}
if(require.main===module){
  const [prompt,bg,seed]=process.argv.slice(2);
  console.log(generate(ctx.open(base.open()),prompt||"stedet",Number(seed||153),bg));
}
module.exports={generate,line,faults,guided};

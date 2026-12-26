"use strict";
const {words}=require("./academy-lm-150.cjs"),{tag}=require("./academy-structure-154.cjs");
const {line}=require("./academy-lm-154.cjs");
function role(g,lex,t){return lex.roles[g.m.ids.get(t)]||tag(t)}
function generate(g,prompt,seed=155,bg="",lex=require("./academy-155.json"),data=require("./academy-154.json"),context=null){
  if(lex.version!==155||lex.documents-lex.added!==data.documents||data.version!==154)throw Error("Incompatible model");
  const stems=new Set(words(bg).slice(-24).filter(t=>t.length>=4).map(t=>t.slice(0,4)));
  const classify=t=>role(g,lex,t);
  function adjust(w){
    const types=context?context.types(w,classify):w.map(classify).join("");
    let s=0;
    if(/^[NRX][VMH]/.test(types))s+=1;
    if(/^A[VMH][NDR]/.test(types))s+=1.5;
    if(/(?:[IM]N|[DP]B|[VMH][VMH]|NNN|BNB)/.test(types))s-=2;
    if(/(?:IB|MB|DN)/.test(types))s+=.6;
    if(/[VMH]$/.test(types))s-=1;
    if(w.slice(1).some(t=>stems.has(t.slice(0,4))))s+=2;
    return s+(context?context.score(w,types):0);
  }
  const first=line(g,data,prompt,seed,bg,"",adjust);
  if(!first.text)return first;
  const initial=words(first.text),labels=context?context.types(initial,classify):initial.map(classify);
  const prior=initial.filter((t,i)=>labels[i]==="N"&&t.length>=4);
  const related=new Set(prior.flatMap(t=>Array.from(g.graph.get(g.m.ids.get(t))?.keys()||[])));
  const second=line(g,data,"her",seed+1,bg,first.text,w=>{
    const bridge=w.slice(1).some(t=>related.has(g.m.ids.get(t))&&!prior.includes(t));
    return adjust(w)+(bridge?2:0);
  });
  const lines=[first.text,second.text].filter(Boolean);
  return {lines,text:lines.join(" ")};
}
function draft(g,request){
  const {opening,topic,seed=155,methodId}=request||{};
  if(typeof opening!=="string"||typeof topic!=="string"||!words(topic).length||!Number.isSafeInteger(seed)||typeof methodId!=="string"||!methodId.trim())throw Error("Invalid brief");
  const result=generate(g,opening,seed,topic);
  return {version:155,methodId,status:result.lines?.length===2?"draft":"incomplete",requiresReview:true,...result};
}
if(require.main===module){
  const g=require("./academy-lm-152.cjs").open(require("./academy-lm-151.cjs").open());
  console.log(generate(g,process.argv[2]||"stedet",155,process.argv[3]||"jernbanen stasjonen tog"));
}
module.exports={role,generate,draft};

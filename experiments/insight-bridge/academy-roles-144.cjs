"use strict";
const sources=require("./academy-sources-144.json");
const {classify}=require("./academy-text-143.cjs");
const previous=require("./academy-143.json").model;
const tokenize=s=>s.normalize("NFC").toLowerCase().match(/\p{L}+/gu)||[];
// Use original UTF-16 offsets, not the first occurrence of a normalized word.
function sourceTokens(s){
  const tokens=Array.from(s.matchAll(/(?:\p{L}\p{M}*)+/gu),m=>({
    word:m[0].normalize("NFC").toLowerCase(),quote:m[0],
    start_utf16:m.index,end_utf16:m.index+m[0].length
  }));
  // Never silently shift the old model's tokenizer for an unusual Unicode case.
  const legacy=tokenize(s);
  if(legacy.length!==tokens.length||legacy.some((w,i)=>w!==tokens[i].word))
    throw Error("Source tokenizer alignment failed");
  return tokens;
}
function targetIndex(s,words,target){
  if(target===null)return words.length;
  if(typeof target==="string"){
    const i=words.indexOf(target);
    if(i<0)throw Error("Missing legacy role token");
    return i;
  }
  if(!target||typeof target!=="object"||
    !Number.isInteger(target.start_utf16)||!Number.isInteger(target.end_utf16)||
    target.start_utf16<0||target.end_utf16<=target.start_utf16||
    s.slice(target.start_utf16,target.end_utf16)!==target.quote)
    throw Error("Invalid source role anchor");
  const i=sourceTokens(s).findIndex(t=>t.start_utf16===target.start_utf16&&
    t.end_utf16===target.end_utf16&&t.quote===target.quote);
  if(i<0)throw Error("Source role anchor must align to one token");
  return i;
}
function trainingExample([s,...targets]){
  const words=tokenize(s);
  if(targets.length!==2)throw Error("Expected two role targets");
  const indices=targets.map(t=>targetIndex(s,words,t));
  if(indices.some(i=>i===words.length)&&indices.some(i=>i!==words.length))
    throw Error("Incomplete role pair");
  return {vectors:[...words,null].map((_,i)=>features(words,i)),indices};
}
const forms=["X førte til Y","Y skyldtes X","X utløste Y","Y kom av X",
  "X forårsaket Y","Y oppstod på grunn av X","X skapte Y","Y ble utløst av X"];
function training(negatives=true){
  const nouns=["streiken","forsinkelsen","regnet","flommen","skaden","stansen","brannen","røyken"];
  const rows=[];
  for(const x of nouns)for(const y of nouns)if(x!==y)
    for(const form of forms)rows.push([form.replace("X",x).replace("Y",y),x,y]);
  if(negatives)for(const [i,x] of nouns.entries()){
    const y=nouns[(i+1)%nouns.length];
    for(const form of ["X førte ikke til Y","Y skyldtes ikke X","X førte kanskje til Y",
      "Y kom etter X","X og Y","X utløste ikke Y","X skapte muligens Y",
      "X førte til en ny Y","Y oppstod etter X","X var før Y","X kom samtidig med Y"])
      rows.push([form.replace("X",x).replace("Y",y),null,null]);
  }
  for(const {lines} of sources)for(const line of lines)rows.push([line,null,null]);
  return rows;
}
function features(words,i){
  if(i===words.length)return ["absent"];
  return ["token",...[-3,-2,-1,1,2,3].map(d=>d+"/"+(words[i+d]??"#"))];
}
function scores(w,vectors){
  return vectors.map(keys=>keys.reduce((s,key)=>s+(w[key]??0),0));
}
function fit(rows=training()){
  const model=[{},{}];
  let seed=144;
  const data=rows.map(trainingExample);
  for(let epoch=0;epoch<20;epoch++){
    for(let i=data.length-1;i>0;i--){
      seed=(Math.imul(1664525,seed)+1013904223)>>>0;
      const j=Math.floor(seed/4294967296*(i+1));
      [data[i],data[j]]=[data[j],data[i]];
    }
    for(const {vectors,indices} of data)model.forEach((w,r)=>{
      const z=scores(w,vectors),max=Math.max(...z);
      const p=z.map(t=>Math.exp(t-max)),sum=p.reduce((a,b)=>a+b);
      vectors.forEach((keys,i)=>{
        const delta=.08*(Number(i===indices[r])-p[i]/sum);
        for(const k of keys)w[k]=(w[k]??0)+delta;
      });
    });
  }
  return model.map(w=>Object.fromEntries(Object.entries(w).map(([k,v])=>[k,+v.toFixed(6)])));
}
function pointerIndices(model,words){
  const vectors=[...words,null].map((_,i)=>features(words,i));
  return model.map(w=>{const z=scores(w,vectors);return z.indexOf(Math.max(...z));});
}
function extract(model,s){
  const words=tokenize(s);
  const [cause,effect]=pointerIndices(model,words).map(i=>words[i]);
  return cause&&effect&&cause!==effect?{cause,effect}:null;
}
// Experimental pointers are exact source candidates, never proof of causality.
function extractAnchored(model,s){
  const tokens=sourceTokens(s),words=tokens.map(t=>t.word);
  const [cause,effect]=pointerIndices(model,words).map(i=>tokens[i]);
  return cause&&effect&&cause.word!==effect.word?{
    cause,effect,interpretation_status:"unreviewed_candidate",causality_verified:false
  }:null;
}
function compare(m,x,y){
  const a=extract(m,x),b=extract(m,y);
  if(!a||!b)return "unknown";
  if(a.effect===b.effect)return a.cause===b.cause?"same":"alternative";
  if(a.effect===b.cause&&a.cause===b.effect)return "reverse";
  return "unknown";
}
function probe(){
  const rows=[];
  for(const [a,b,c] of [["tørken","avlingssvikten","frosten"],["uværet","strømbruddet","lynnedslaget"],
    ["raset","sperringen","ulykken"],["panikken","trengselen","evakueringen"]]){
    for(const [left,right] of [["X førte til Y","Y skyldtes X"],["Y kom av X","X utløste Y"],
      ["X skapte Y","Y ble utløst av X"],["Ifølge avisen forårsaket X Y","Y oppstod på grunn av X ifølge avisen"],
      ["X medførte Y","Y var et resultat av X"],["Y hadde sin årsak i X","X resulterte i Y"]]){
      const render=(f,x,y)=>f.replace("X",x).replace("Y",y);
      for(const [target,x,y] of [["same",a,b],["alternative",c,b],["reverse",b,a]])
        rows.push({target,x:render(left,a,b),y:render(right,x,y),group:left.startsWith("Ifølge")?"extended":left.includes("medførte")||left.includes("årsak")?"novel":"familiar"});
    }
  }
  return rows;
}
function evaluate(m){
  const out={};
  for(const {x,y,target,group} of probe()){
    const k=group+"_"+target;
    const row=out[k]??={n:0,correct:0,unknown:0,previousSame:0,previousAlternative:0};
    const answer=compare(m,x,y),base=classify(previous,x,y).answer;
    row.n++;
    row.correct+=Number(answer===target);
    row.unknown+=Number(answer==="unknown");
    row.previousSame+=Number(base===0);
    row.previousAlternative+=Number(base===2);
  }
  const negatives=["Raset førte ikke til sperringen","Raset førte kanskje til sperringen",
    "Raset kom etter sperringen","Raset og sperringen","Raset førte til en lang sperring",
    "Tørken var neppe årsaken til avlingssvikten","Uværet utløste trolig strømbruddet",
    "Panikken ble ikke utløst av trengselen","Ulykken skjedde før sperringen",
    "Frosten forårsaket ikke avlingssvikten","Strømbruddet skyldtes muligens uværet",
    "Det er uklart om raset førte til sperringen"];
  out.abstentions=negatives.map(s=>extract(m,s)===null);
  return out;
}
if(require.main===module){
  const model=fit();
  console.log(JSON.stringify({model,results:evaluate(model),control:evaluate(fit(training(false)))}));
}
module.exports={fit,training,probe,extract,compare,evaluate,sourceTokens,trainingExample,extractAnchored};

"use strict";
const {createHash}=require("node:crypto");
const lm=require("./academy-lm-148.cjs");
const {normalize,alphabet}=require("./academy-data-148.cjs");
const finite=new Set(("er var ble blir har hadde kan kunne skal skulle må måtte vil ville "+
  "kommer reiser venter jobber sier ser spør drar ligger står går lå fikk tar får gir viser "+
  "åpner åpnet stenger stengte kjører stopper leser sover arbeider skriver bor synger "+
  "spiller ringer trenger finnes gjelder lærer lever besøker hører renner bygger rommer "+
  "binder knytter inngår forteller møter møtes driver bruker lager velger finner "+
  "holder setter bringer flytter ønsker").split(" "));
const conjunctions=new Set("fordi hvis at om dersom mens siden".split(" "));
const adverbs=new Set("ikke aldri alltid sjelden ofte".split(" "));
const front=new Set("nå snart her der da tidligere senere derfor ute inne først fremdeles plutselig deretter likevel fortsatt endelig".split(" "));
const prep=new Set("i på ved etter før under gjennom om fra til".split(" "));
const tokens=text=>text.normalize("NFC").toLowerCase().match(/[\p{L}\p{N}]+/gu)||[];
function firstLength(words){
  if(front.has(words[0])) return 1;
  if(prep.has(words[0]) || words.slice(0,2).join(" ")==="den gangen") return 2;
  return 0;
}
// A small closed lexical analyser, not a full Norwegian parser.
// Tag the start of each clause, with no feature for the identity of a noun.
function features(text){
  const words=tokens(text), out=[];
  let offset=0;
  while(offset<words.length){
    const head=offset?"C":"B";
    const size=offset?0:firstLength(words);
    const tags=[head];
    if(size) tags.push("F");
    let i=offset+size;
    for(;i<words.length;i++){
      const word=words[i];
      if(i>offset && conjunctions.has(word)) break;
      const tag=finite.has(word)?"V":adverbs.has(word)?"A":"X";
      if(tag==="X" && tags.at(-1)==="X") continue;
      if(tags.length<6) tags.push(tag);
    }
    for(let n=2;n<=Math.min(tags.length,5);n++) out.push(tags.slice(0,n).join(""));
    offset=i+1;
  }
  return out;
}
function syntax(weights,text){
  return features(text).reduce((n,k)=>n+(weights[k]??0),0);
}
function fit(pairs){
  const weights={};
  const rows=pairs.map(([good,bad])=>[features(good),features(bad)]);
  for(let epoch=0;epoch<24;epoch++){
    for(const [a,b] of rows){
      const sum=xs=>xs.reduce((v,k)=>v+(weights[k]||0),0);
      const step=.08/(1+Math.exp(sum(a)-sum(b)));
      for(const k of a) weights[k]=(weights[k]||0)+step;
      for(const k of b) weights[k]=(weights[k]||0)-step;
    }
  }
  return {version:149,examples:pairs.length,
    trainingHash:createHash("sha256").update(JSON.stringify(pairs)).digest("hex"),
    weights:Object.fromEntries(Object.entries(weights).map(([k,v])=>[k,+v.toFixed(8)]))};
}
let base;
function bits(text){
  base??=lm.unpack(require("./academy-148.json"));
  let ctx="",loss=0;
  for(const c of normalize(text)){
    loss-=Math.log2(lm.predict(base,ctx)[alphabet.indexOf(c)]);
    ctx=(ctx+c).slice(-lm.K);
  }
  return loss;
}
function compare(a,b,model=require("./academy-149.json")){
  if(model.version!==149) throw Error("Wrong model version");
  if(!tokens(a).length || tokens(a).sort().join(" ")!==tokens(b).sort().join(" "))
    throw Error("Expected two orders of the same words");
  const delta=bits(b)-bits(a);
  const margin=syntax(model.weights,a)-syntax(model.weights,b);
  // Bound the character contribution so isolated spelling preferences do not dominate.
  const combined=margin+Math.tanh(delta/10);
  return {baseline:Math.sign(delta),order:Math.sign(combined),margin,delta};
}

// Propose at most one adjacent swap per simple sentence. Leave ambiguous inputs alone.
function suggest(sentence,model=require("./academy-149.json")){
  const keep={text:sentence,changed:false};
  if(!/^[\p{L}\p{N}]+(?: [\p{L}\p{N}]+){2,59}\.$/u.test(sentence)) return keep;
  const parts=sentence.slice(0,-1).split(" "), w=tokens(sentence);
  // Avoid treating a preposition as a subordinator or splitting a noun phrase.
  if(conjunctions.has(w[0]) || w.some((x,i)=>i>0 && ["om","siden"].includes(x)
    && !["spør","lurer","vet"].includes(w[i-1]))) return keep;
  if(w.includes("som") || w.includes("og") || w.includes("eller")) return keep;
  const candidates=new Set();
  const start=firstLength(w);
  const determiner=new Set(["en","et","ei","den","det","de","dette","denne","disse","min","mitt","sin","sitt"]);
  if(start===2 && prep.has(w[0]) && (determiner.has(w[1]) || /^(hele|neste|siste|flere|mange|to|tre|fire|fem)$/.test(w[1]))) return keep;
  if(start && !prep.has(w[start]) && !finite.has(w[start]) && !adverbs.has(w[start]) && finite.has(w[start+1]))
    candidates.add(start);
  for(let i=1;i<w.length-1;i++){
    if((adverbs.has(w[i]) && finite.has(w[i+1])) ||
       (finite.has(w[i]) && adverbs.has(w[i+1]))) candidates.add(i);
  }
  if(candidates.size!==1) return keep;
  const [i]=candidates;
  if(i===start && (conjunctions.has(w[i]) || /^(og|å|av|for|med|uten)$/.test(w[i]))) return keep;
  [parts[i],parts[i+1]]=[parts[i+1],parts[i]];
  const text=parts.join(" ")+".";
  const result=compare(text,sentence,model);
  return result.order>0 && result.margin>1 ? {text,changed:true} : keep;
}
function revise(text,model){
  return text.split(/(?<=[.!?])(\s+)/u).map(s=>suggest(s,model).text).join("");
}
if(require.main===module){
  if(process.argv[2]==="--train")
    console.log(JSON.stringify(fit(require("./academy-training-149.cjs").trainingPairs()),null,2));
  else console.log(revise(process.argv.slice(2).join(" ")));
}
module.exports={fit,features,syntax,bits,compare,suggest,revise};

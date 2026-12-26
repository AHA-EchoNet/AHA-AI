"use strict";
const {words}=require("./academy-lm-150.cjs"),v156=require("./academy-lm-156.cjs");
const pronouns=new Set("jeg du hun han vi dere de man".split(" "));
function inspect(g,text){
  const w=words(text),labels=v156.analyze(g,text).map(x=>x.role),flags=[];
  if(w.length===0)return {labels,flags:["empty"]};
  const finite=r=>["V","M","H"].includes(r);
  if(["her","nå","derfor","senere"].includes(w[0])&&finite(labels[1])&&["P","C","I"].includes(labels[2]))flags.push("possible-missing-subject");
  if(pronouns.has(w[0])&&finite(labels[1])&&finite(labels[2])&&!["H","M"].includes(labels[1]))flags.push("adjacent-finite-verbs");
  if(labels.at(-1)&&["P","I","D","S","M","H","C"].includes(labels.at(-1)))flags.push("unfinished");
  if(w[0]==="her"&&w[1]==="i"&&w.length<5)flags.push("possibly-fragment");
  return {labels,flags};
}
module.exports={inspect};

(function(root){
"use strict";
const words=s=>new Set((s.normalize("NFC").toLowerCase().match(/[\p{L}\p{N}_]+/gu)||[]));
function search(data,question,limit=3){
  if(data.mode!=="demo"||typeof question!=="string"||!question.trim()||question.length>2000)
    throw new Error("Ugyldig demonstrasjonsspørsmål");
  const stop=new Set(data.stopwords), terms=[...words(question)].filter(x=>!stop.has(x));
  if(!terms.length)return [];
  const hits=[];
  for(const row of data.rows){
    const title=words(row.title),body=words(row.text);
    const matched=terms.filter(t=>title.has(t)||body.has(t));
    if(!matched.length||2*matched.length<terms.length)continue;
    const score=terms.reduce((n,t)=>n+3*Number(title.has(t))+Number(body.has(t)),0);
    hits.push({...row,score});
  }
  return hits.sort((a,b)=>b.score-a.score||(a.id<b.id?-1:a.id>b.id?1:0)).slice(0,limit);
}
if(typeof module!=="undefined"&&module.exports)module.exports={search};
else root.AHA_SEARCH=search;
})(globalThis);

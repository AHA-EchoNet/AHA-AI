(function(root){
"use strict";
const words=s=>new Set((s.normalize("NFC").toLowerCase().match(/[\p{L}\p{N}_]+/gu)||[]));
function validate(data,question){
  if(data.mode!=="demo"||typeof question!=="string"||!question.trim()||question.length>2000)
    throw new Error("Ugyldig demonstrasjonsspørsmål");
}
function scoped(rows,topic){
  if(topic==="")return rows;
  if(typeof topic!=="string"||topic.length>160)throw new Error("Ugyldig kildeemne");
  const terms=words(topic);
  if(!terms.size)throw new Error("Ugyldig kildeemne");
  return rows.filter(row=>[...terms].every(term=>words(row.title).has(term)));
}
function search(data,question,limit=3,topic=""){
  validate(data,question);
  const stop=new Set(data.stopwords), terms=[...words(question)].filter(x=>!stop.has(x));
  if(!terms.length)return [];
  const hits=[];
  for(const row of scoped(data.rows,topic)){
    const title=words(row.title),body=words(row.text);
    const matched=terms.filter(t=>title.has(t)||body.has(t));
    if(!matched.length||2*matched.length<terms.length)continue;
    const score=terms.reduce((n,t)=>n+3*Number(title.has(t))+Number(body.has(t)),0);
    hits.push({...row,score});
  }
  return hits.sort((a,b)=>b.score-a.score||(a.id<b.id?-1:a.id>b.id?1:0)).slice(0,limit);
}
function findGrounded(data,question,topic=""){
  validate(data,question);
  const q=question.trim().toLowerCase().replace(/\s+/g," ");
  if(!data.routes||!Object.hasOwn(data.routes.questions,q))return null;
  const key=data.routes.questions[q];
  const outcomes=data.routes.outcomes[key];
  const rows=scoped(data.rows,topic);
  const candidates=rows.filter(row=>Object.hasOwn(outcomes,row.id)).map(row=>({row,...outcomes[row.id]}));
  if((key.startsWith("topic:")||key.startsWith("definition:"))&&!candidates.length)return null;
  const clear=candidates.filter(entry=>entry.status==="answered");
  const possible=candidates.filter(entry=>entry.status!=="not_in_source");
  const titles=[...possible].sort((a,b)=>a.row.id<b.row.id?-1:a.row.id>b.row.id?1:0)
    .slice(0,8).map(entry=>entry.row.title);
  if(clear.length>1||possible.some(entry=>entry.status==="ambiguous"))
    return {status:"ambiguous",titles};
  if(possible.some(entry=>entry.status!=="answered"))
    return {status:"needs_review",titles};
  if(!clear.length)return {status:"not_in_source"};
  const [{row,answer,quote}]=clear;
  return {status:"answered",answer,quote,source:row};
}
if(typeof module!=="undefined"&&module.exports)module.exports={search,findGrounded};
else {root.AHA_SEARCH=search;root.AHA_FIND_GROUNDED=findGrounded;}
})(globalThis);

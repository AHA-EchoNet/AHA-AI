"use strict";
const $=id=>document.getElementById(id);
const data=globalThis.AHA_DEMO;
const conversation=$("conversation"),question=$("question"),topic=$("topic"),send=$("send");
function node(tag,text,cls){
  const el=document.createElement(tag);
  if(text!==undefined)el.textContent=text;
  if(cls)el.className=cls;
  return el;
}
function source(hit,quote=hit.text){
  const article=node("article",undefined,"source");
  article.append(node("h3",hit.title),node("p",quote),
                 node("p","Syntetisk demonstrasjonskilde · "+hit.id+" · "+hit.revision,"footnote"));
  return article;
}
function groundedReply(result,reply,text){
  if(result.status==="compared"){
    reply.append(node("h3","To faglige beskrivelser","grounded-answer"),
      node("p","Slik beskriver demokildene begrepene. Dette er ikke en bekreftet analyse av forskjellen."));
    for(const side of result.sides)reply.append(source(side.source,side.quote));
    return;
  }
  if(result.status==="answered"){
    reply.append(node("h3","Svar: "+result.answer,"grounded-answer"),
                 source(result.source,result.quote));
    return;
  }
  const status={
    ambiguous:"Flere kilder eller svar passer. Avgrens søket med en kildetittel.",
    needs_review:"En mulig kilde kan ikke tolkes sikkert. AHA lar være å gjette.",
    not_in_source:"Jeg fant ikke støtte for et svar i dette kildesøket.",
  };
  reply.append(node("p",status[result.status]));
  if(result.titles?.length){
    const options=node("div",undefined,"source-options");
    for(const title of new Set(result.titles)){
      const button=node("button","Velg "+title);
      button.type="button";
      button.addEventListener("click",()=>{topic.value=title;ask(text,title);});
      options.append(button);
    }
    reply.append(options);
  }
}
function ask(text,scope=topic.value.trim()){
  if(!data||data.mode!=="demo"||!text.trim())return;
  const turn=node("article",undefined,"turn"),reply=node("div",undefined,"response");
  turn.append(node("p",text+(scope?"\nEmne: "+scope:""),"user"),reply);
  let hits;
  try{
    const grounded=globalThis.AHA_FIND_GROUNDED(data,text,scope);
    if(grounded){
      groundedReply(grounded,reply,text);
      conversation.append(turn);question.value="";
      turn.scrollIntoView({block:"nearest"});
      return;
    }
    hits=globalThis.AHA_SEARCH(data,text,3,scope);
  }
  catch{reply.append(node("p","Kunne ikke behandle spørsmålet.","error"));conversation.append(turn);return;}
  reply.append(node("p",hits.length?
      "Her er mulige relevante demo-utdrag. Dette er ikke et verifisert svar.":
      "Jeg fant ingen tilstrekkelig relevant kilde i demonstrasjonen."));
  for(const hit of hits)reply.append(source(hit));
  conversation.append(turn);question.value="";
  turn.scrollIntoView({block:"nearest"});
}
$("ask").addEventListener("submit",e=>{e.preventDefault();ask(question.value.trim());});
$("clear").addEventListener("click",()=>{conversation.replaceChildren();question.value="";topic.value="";question.focus();});
if(data&&data.mode==="demo"&&typeof globalThis.AHA_SEARCH==="function"){
  $("mode").textContent="Demomodus · "+data.rows.length+" søkbare utdrag · "+($("micro-panel")?"Micro tilgjengelig separat":"Ingen språkmodell tilkoblet");
  for(const example of [...data.rows.slice(0,3).map(row=>row.title),"Hvem åpnet?","Hvem lukket?"]){
    const button=node("button",example);button.type="button";
    button.addEventListener("click",()=>{topic.value="";ask(example,"");});$("examples").append(button);
  }
  send.disabled=false;
}else{$("mode").textContent="Demomaterialet kunne ikke lastes.";}

(function(){
  const panel=$("study-output");
  const button=$("study-run");
  if($("micro-panel"))$("micro-nav").hidden=false;
  button.addEventListener("click",()=>{
    panel.replaceChildren();
    const plan=data?.study;
    if(data?.mode!=="demo"||plan?.status!=="documented_plan"){
      panel.append(node("p","Ingen dokumentert læringssti tilgjengelig."));return;
    }
    const rows=new Map(data.rows.map(row=>[row.id,row]));
    const list=node("ol",undefined,"study-steps");
    for(const step of plan.sequence){
      const row=rows.get(step.record_id);
      if(!row){panel.replaceChildren(node("p","Læringsstien kunne ikke vises."));return;}
      const li=node("li");
      li.append(node("h3",step.title),node("p",row.text),
                node("p","Syntetisk kilde · "+row.id+" · "+row.revision,"footnote"));
      list.append(li);
    }
    panel.append(node("p","Foreslått rekkefølge fra dokumenterte demo-forbindelser."),list);
    for(const edge of plan.evidence){
      const details=node("details");
      details.append(node("summary",rows.get(edge.from).title+" → "+rows.get(edge.to).title));
      for(const excerpt of edge.excerpts)details.append(source(rows.get(excerpt.record_id),excerpt.quote));
      panel.append(details);
    }
    panel.append(node("p","Læringssti, ikke et nytt faktasvar eller en logisk slutning.","footnote"));
  });
})();

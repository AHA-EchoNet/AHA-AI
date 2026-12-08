"use strict";
const $=id=>document.getElementById(id);
const data=globalThis.AHA_DEMO;
const conversation=$("conversation"),question=$("question"),send=$("send");
function node(tag,text,cls){
  const el=document.createElement(tag);
  if(text!==undefined)el.textContent=text;
  if(cls)el.className=cls;
  return el;
}
function ask(text){
  if(!data||data.mode!=="demo"||!text.trim())return;
  const turn=node("article",undefined,"turn"),reply=node("div",undefined,"response");
  turn.append(node("p",text,"user"),reply);
  let hits;
  try{hits=globalThis.AHA_SEARCH(data,text);}
  catch{reply.append(node("p","Kunne ikke behandle spørsmålet.","error"));conversation.append(turn);return;}
  reply.append(node("p",hits.length?
      "Her er mulige relevante demo-utdrag. Dette er ikke et verifisert svar.":
      "Jeg fant ingen tilstrekkelig relevant kilde i demonstrasjonen."));
  for(const hit of hits){
    const article=node("article",undefined,"source");
    article.append(node("h3",hit.title),node("p",hit.text),
                   node("p","Syntetisk demonstrasjonskilde · "+hit.id,"footnote"));
    reply.append(article);
  }
  conversation.append(turn);question.value="";
  turn.scrollIntoView({block:"nearest"});
}
$("ask").addEventListener("submit",e=>{e.preventDefault();ask(question.value.trim());});
$("clear").addEventListener("click",()=>{conversation.replaceChildren();question.value="";question.focus();});
if(data&&data.mode==="demo"&&typeof globalThis.AHA_SEARCH==="function"){
  $("mode").textContent="Demomodus · "+data.rows.length+" søkbare utdrag · "+($("micro-panel")?"Micro tilgjengelig separat":"Ingen språkmodell tilkoblet");
  for(const row of data.rows.slice(0,5)){
    const button=node("button",row.title);button.type="button";
    button.addEventListener("click",()=>ask(row.title));$("examples").append(button);
  }
  send.disabled=false;
}else{$("mode").textContent="Demomaterialet kunne ikke lastes.";}

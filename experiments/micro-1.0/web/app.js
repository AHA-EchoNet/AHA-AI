"use strict";
const $=id=>document.getElementById(id);
const conversation=$("conversation"), question=$("question"), topic=$("topic"), send=$("send");
let ready=false,busy=false;
function node(tag,text,cls){
  const el=document.createElement(tag);
  if(text!==undefined) el.textContent=text;
  if(cls) el.className=cls;
  return el;
}
function render(result,target){
  target.replaceChildren();
  if(result.status==="grounded_answer") target.append(node("h3","Svar: "+result.answer,"grounded-answer"));
  target.append(node("p",result.message));
  if(result.grounded?.candidates?.length){
    const list=node("ul",undefined,"candidate-sources");
    for(const candidate of result.grounded.candidates) list.append(node("li",candidate.title));
    target.append(list);
  }
  for(const hit of result.evidence){
    const section=node("article",undefined,"source");
    section.append(node("h3",hit.title),node("p",hit.quote));
    for(const ref of hit.citations){
      try{
        const url=new URL(ref.url);
        if(url.protocol!=="https:"||url.username||url.password) continue;
        const link=node("a","Kilde · "+url.hostname+" · "+ref.revision);
        link.href=url.href;link.target="_blank";link.rel="noopener noreferrer";
        section.append(link);
      }catch{}
    }
    target.append(section);
  }
  const draft=result.experimental_generation;
  if(draft){
    const block=node("div",undefined,"draft");
    block.append(node("strong","Eksperimentell modelltekst – ikke faktasjekket"));
    block.append(node("p",draft.status==="context_too_long"?
      "Kilden og spørsmålet får ikke plass i modellens kontekstvindu.":draft.text));
    if(draft.valid_utf8===false) block.append(node("p","Modellen genererte ugyldige språktegn."));
    target.append(block);
  }
}
async function init(){
  try{
    const response=await fetch("/api/info",{cache:"no-store"});
    if(!response.ok) throw new Error();
    const info=await response.json();
    $("mode").textContent=info.mode==="demo"?
      "Demomodus – syntetiske testkilder, ikke AHA-produksjonsdata.":"Godkjent kildekorpus · lokal tilgang";
    $("draft-option").hidden=!info.draft_available;
    ready=true;send.disabled=false;
  }catch{$("mode").textContent="Kunnskapsmotoren er utilgjengelig.";}
}
$("clear").addEventListener("click",()=>{
  if(busy) return;
  conversation.replaceChildren();question.value="";topic.value="";question.focus();
});
$("ask").addEventListener("submit",async event=>{
  event.preventDefault();
  const text=question.value.trim();
  const scope=topic.value.trim();
  if(!ready||busy||!text) return;
  busy=true;send.disabled=true;$("clear").disabled=true;
  const turn=node("article",undefined,"turn"), reply=node("div",undefined,"response");
  turn.append(node("p",text+(scope?"\nEmne: "+scope:""),"user"),reply);
  reply.append(node("p","Søker i kildene …"));
  conversation.append(turn);question.value="";
  try{
    const response=await fetch("/api/ask",{method:"POST",headers:{
      "Content-Type":"application/json","X-AHA-Request":"1"},
      body:JSON.stringify({question:text,topic:scope,draft:!$("draft-option").hidden&&$("draft").checked})});
    const result=await response.json();
    if(!response.ok){reply.replaceChildren(node("p",result.error||"Forespørselen mislyktes.","error"));return;}
    render(result,reply);
  }catch{reply.replaceChildren(node("p","Kunne ikke koble til lokal kunnskapsmotor.","error"));}
  finally{busy=false;send.disabled=false;$("clear").disabled=false;question.focus();}
});
init();

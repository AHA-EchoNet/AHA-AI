const $=id=>document.getElementById(id),token=document.querySelector('meta[name="film-token"]').content;
let state=null,index=0,busy=false;
const statusLabels={preview:"Forslag klart. Ingen endringer er gjennomført.",review:"Analyse ferdig. Ingen endringer er gjennomført.",recorded:"Revisjonskontroll lagret.",history:"Revisjonshistorikk hentet.","no-change":"Ingen nye endringer.","already-registered":"Utgangspunktet er allerede registrert.",missing:"Datagrunnlaget mangler.",clarify:"Instruksjonen må avklares."};
const labels={direction:"Spillestil",lens:"Objektiv",fillPower:"Utfyllingslys",softness:"Lysmykhet",amount:"Bevegelsesstyrke",exposure:"Eksponering",pacing:"Tempo",conflictLevel:"Konfliktnivå",emotionalWeight:"Emosjonell vekt",blocking:"Plassering",look:"Fargeuttrykk"};
const directions={inherit:"Arvet",neutral:"Nøytral",guarded:"Tilbakeholden",curious:"Nysgjerrig",uneasy:"Urolig",resolved:"Besluttsom"};
function node(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;}
function displayValue(v){return directions[v]??(typeof v==="object"?JSON.stringify(v):String(v));}
function row(title,details,extra){const n=node("div",undefined,"finding");n.append(node("strong",title));if(details)n.append(node("p",details));if(extra)n.append(node("small",extra));$("result").append(n);}
function render(){
 if(!state)return;
 const lines=state.scene.lines;
 index=Math.min(index,lines.length-1);const shot=lines[index];
 $("scene-title").textContent=state.scene.title;$("revision").textContent="Revisjon "+state.revision;
 $("shot-title").textContent="Klipp "+(index+1)+" · Rolle "+shot.role;
 $("dialogue").textContent=shot.text||"Uten replikk";
 $("shot-values").textContent=displayValue(shot.direction)+" · "+shot.cameraSetup.lens+" mm · "+shot.duration+" sek";
 $("history-count").textContent=state.historyCount+" kontrollpunkter";
 $("shots").replaceChildren(...lines.map((l,i)=>{const b=node("button","Klipp "+(i+1)+" · "+l.role+" · "+l.cameraSetup.lens+" mm");b.type="button";b.setAttribute("aria-pressed",String(i===index));b.dataset.shot=i;b.disabled=busy;b.onclick=()=>{index=i;render();};return b;}));
 $("apply").disabled=busy||!state.pending||!state.preview;$("discard").disabled=busy||!state.pending;$("undo").disabled=busy||!state.undo;
 $("request").disabled=busy;
 for(const b of document.querySelectorAll("[data-command],[data-journal]"))b.disabled=busy;
}
function show(r){
 $("result").replaceChildren();
 $("status").textContent=r.applied?"Endringer godkjent og lagret.":r.undone?"Endringer angret.":r.discarded?"Forslag avvist.":(statusLabels[r.status]||r.status||"Kontroll fullført.");
 if(r.message&&r.status!=="preview")row("Melding",r.message);
 if(r.status==="preview"){
  if(Array.isArray(r.changes))for(const c of r.changes){const field=c.path.at(-1);const shot=c.path[1]==="lines"?"Klipp "+(Number(c.path[2])+1)+" · ":"";row(shot+(labels[field]||field),displayValue(c.before)+" → "+displayValue(c.after),c.specialist);}
  else if(r.changes){const c=r.changes;row(labels[c.field]||"Manusendring",displayValue(c.before)+" → "+displayValue(c.after),c.scene);}
  if(r.caveat)row("Avgrensning",r.caveat);
 }
 for(const o of (r.observations||r.review?.observations||[]))row(o.kind,o.evidence?.quote,o.question);
 if(r.roles)for(const [role,data] of Object.entries(r.roles)){row("Rolle "+role,data.declarations.map(d=>d.evidence.quote).join(" / ")||"Ingen eksplisitte mål registrert.",data.questions.join(" "));}
 for(const t of r.tensions||[])row("Mulig målkonflikt",t.evidence.map(e=>e.quote).join(" / "),t.question);
 for(const t of r.tasks||[])row(t.title,t.question||t.code,t.phase+" · "+t.kind);
 if(r.comparison){for(const [key,label] of Object.entries({stillObserved:"Fortsatt observert",newlyObserved:"Nytt funn",notObservedOnRecheck:"Ikke observert ved ny kontroll",requiresReview:"Krever videre vurdering"})){const items=r.comparison[key]||[];row(label+" · "+items.length,items.map(t=>t.area+": "+t.code).join(" · "));}}
 for(const e of r.history?.entries||[])row("Revisjon "+e.plan.revision,e.kind==="baseline"?"Utgangspunkt":"Kontrollpunkt",e.plan.tasks.length+" funnkategorier");
 if(r.status==="review"&&!$("result").childElementCount)row("Analyse",r.method||r.scope||"Kontroll fullført.");
}
async function api(path,body){
 const response=await fetch(path,{method:body?"POST":"GET",headers:{"x-film-token":token,...(body?{"content-type":"application/json"}:{})},...(body?{body:JSON.stringify(body)}:{})});
 const result=await response.json();if(!response.ok)throw Error(result.error||"Feil ved prosjektkontroll");return result;
}
async function refresh(){state=await api("/api/state");render();}
async function act(action,extra={}){
 if(busy||!state)return;
 busy=true;render();
 try{const result=await api("/api/action",{action,revision:state.revision,...extra});state=result.state;show(result.result);}
 catch(e){$("status").textContent="Kunne ikke fullføre: "+e.message;try{await refresh();if(state.preview)show(state.preview);else $("result").replaceChildren();}catch{}}
 finally{busy=false;render();}
}
function request(text){const writing=["registrer revisjonsgrunnlaget","registrer ny revisjonskontroll"].includes(text.trim().toLocaleLowerCase("nb-NO").replace(/[.!?]$/u,""));if(writing&&!window.confirm("Lagre dette kontrollpunktet i prosjektets lokale revisjonshistorikk?"))return;return act("request",{text,index,confirmed:writing});}
$("request").onclick=()=>request($("instruction").value);
for(const b of document.querySelectorAll("[data-command]"))b.onclick=()=>{$("instruction").value=b.dataset.command;return request(b.dataset.command);};
for(const b of document.querySelectorAll("[data-journal]"))b.onclick=()=>request(b.dataset.journal);
$("apply").onclick=()=>{if(window.confirm("Godkjenn de viste endringene i prosjektet?"))act("apply",{id:state.pending,confirmed:true});};
$("discard").onclick=()=>act("discard",{id:state.pending});
$("undo").onclick=()=>{if(window.confirm("Angre siste godkjente endring?"))act("undo",{id:state.undo,confirmed:true});};
try{await refresh();if(state.preview)show(state.preview);else $("status").textContent="Prosjektet er klart.";}catch(e){$("status").textContent="Kunne ikke åpne prosjektet: "+e.message;}

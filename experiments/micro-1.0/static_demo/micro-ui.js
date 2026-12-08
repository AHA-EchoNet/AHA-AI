"use strict";
(function(){
const button=document.getElementById("micro-run"),output=document.getElementById("micro-output");
let worker=null,busy=false,timer;
function done(text){clearTimeout(timer);busy=false;button.disabled=false;output.textContent=text;}
function reset(){if(worker)worker.terminate();worker=null;}
button.addEventListener("click",()=>{
  const prompt=document.getElementById("micro-prompt").value.trim();
  if(!prompt||busy)return;
  busy=true;button.disabled=true;output.textContent="Kjører egen modell på enheten …";
  try{
    if(!worker){
      worker=new Worker("./micro-worker.js");
      worker.onmessage=e=>{
        if(!e.data.ok){reset();done("Modellen kunne ikke generere tekst.");return;}
        const r=e.data.result;
        done((r.text||"(Tom fortsettelse)")+(r.valid_utf8?"":"\nUgyldige språktegn er erstattet."));
      };
      worker.onerror=()=>{reset();done("Modellen kunne ikke startes i denne nettleseren.");};
    }
    timer=setTimeout(()=>{reset();done("Lokal modellkjøring tok for lang tid.");},30000);
    worker.postMessage({prompt});
  }catch{reset();done("Nettleseren støtter ikke denne modellkjøringen.");}
});
})();

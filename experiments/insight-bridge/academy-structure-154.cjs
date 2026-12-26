"use strict";
const {sentences,words}=require("./academy-lm-150.cjs");
const groups={
 V:"er var finnes ligger lå står sto viser gir knytter forteller rommer åpnet fikk fører binder danner fungerer brukes gjør gjorde kom heter kalles hører regnes framstår preger forbinder følger omfatter vokste startet markerer spiller utgjør vitner tilhører representerer minner ser knyttes finner møtes går gikk hang møter skaper gjelder betyr handler ligger arbeider kommer bor lever består viser beskriver bruker besøker samlet",
 M:"kan skal må bør vil kunne skulle måtte ville burde",
 H:"har hadde blir ble",
 D:"en et ei denne dette disse noen flere mange alle",
 R:"jeg du hun han vi dere de den det man hvem",
 C:"og men eller samt",
 P:"i til fra ved på av med mellom gjennom over under etter før mot hos uten for om blant langs rundt",
 S:"som fordi når hvis mens at da hvordan der hvor selv",
 A:"her nå også ikke ofte alltid aldri fortsatt senere derfor slik igjen særlig bare allerede sammen",
 I:"å"
};
const lookup=new Map(Object.entries(groups).flatMap(([k,s])=>s.split(" ").map(w=>[w,k])));
function tag(w){return lookup.get(w)||(/(?:ende|lige|lig|isk|iske)$/.test(w)?"J":"X")}
function training(){
  const docs=require("./academy-data-151.cjs").training().docs;
  const seen=new Set(docs.map(s=>words(s).join(" "))),extra=[];
  // training() verifies the pinned source blobs before extraction.
  for(const {path} of require("./academy-corpus-148.json").lessons){
    const raw=require("node:fs").readFileSync(require("node:path").join(process.env.AHA_ROOT,path),"utf8");
    for(const row of raw.split(/\r?\n/)){
      const match=row.match(/^(?:\*\*)?(?:Eksempel|Øvelse):(?:\*\*)?\s*(.+)/);
      if(!match)continue;
      const key=words(match[1]).join(" ");
      if(key&&!seen.has(key)){extra.push(match[1]);seen.add(key)}
    }
  }
  return {docs:docs.concat(extra),added:extra.length,addedWords:words(extra.join(" ")).length};
}
function fit({docs,added,addedWords}){
  const rows={};let count=0;
  for(const doc of docs)for(const w of sentences(doc)){
    if(w.length<4)continue;
    count++;
    let history="^^^";
    for(const t of [...w.map(tag),"$"]){
      for(let n=1;n<=3;n++){
        const r=rows[history.slice(-n)]??={total:0};
        r[t]=(r[t]||0)+1;r.total++;
      }
      history=(history+t).slice(-3);
    }
  }
  return {version:154,documents:docs.length,added,addedWords,count,rows};
}
function syntax(data,w){
  let h="^^^",score=0;
  for(const t of [...w.map(tag),"$"]){
    let p=1/(Object.keys(groups).length+3);
    for(let n=1;n<=3;n++){
      const r=data.rows[h.slice(-n)];
      if(r)p=((r[t]||0)+8*p)/(r.total+8);
    }
    score+=Math.log(p);h=(h+t).slice(-3);
  }
  return score/(1+w.length);
}
if(require.main===module)console.log(JSON.stringify(fit(training())));
module.exports={tag,fit,training,syntax};

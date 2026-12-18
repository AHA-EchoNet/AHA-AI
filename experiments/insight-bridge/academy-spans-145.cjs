"use strict";
const hg=require("./academy-hg-145.json");
const previous=require("./academy-roles-144.cjs");
const frozen=require("./academy-144.json").model;
const tokens=s=>s.toLowerCase().normalize("NFC").match(/[\p{L}\p{N}]+/gu)||[];
const norm=s=>tokens(s).join(" ");
const direct=["førte til","utløste","skapte","ga","medførte","resulterte i","bidro til","forårsaket"];
const inverse=["skyldtes","kom av","var et resultat av","ble utløst av","oppstod på grunn av"];
function row([left,link,right],rev=false){
  return {s:[left,link,right].join(" "),gold:{cause:norm(rev?right:left),effect:norm(rev?left:right)}};
}
function training(useHG=true){
  const rows=[];
  const causes=["høy vannstand","en lang streik","frost i bakken","rask vekst i byen","raset","den kraftige vinden"];
  const effects=["stans i driften","stengte veier","skader på broen","store forsinkelser","prisvekst","endringer i planen"];
  for(const a of causes)for(const b of effects){
    for(const v of direct)rows.push(row([a,v,b]));
    for(const v of inverse)rows.push(row([b,v,a],true));
    for(const v of ["førte ikke til","utløste kanskje","kom etter","og","kan ha skapt","bidro neppe til"])
      rows.push({s:[a,v,b].join(" "),gold:null});
  }
  if(useHG)for(const x of hg)if(x.split==="train")rows.push(row(x.parts));
  return rows;
}
function candidates(w){
  const out=[{keys:["none"],value:null}];
  for(let i=1;i<w.length-1;i++)for(let j=i+1;j<=Math.min(i+4,w.length-1);j++){
    const link=w.slice(i,j).join(" "),left=w.slice(0,i).join(" "),right=w.slice(j).join(" ");
    for(const d of [0,1]){
      const keys=["bias","len"+(j-i),"link="+link,"first="+w[i],"last="+w[j-1],
        "prev="+w[i-1],"next="+w[j]].map(k=>d+"/"+k);
      out.push({keys,value:{cause:d?right:left,effect:d?left:right}});
    }
  }
  return out;
}
function best(m,choices){
  let top=-Infinity,answer;
  for(const c of choices){
    const z=c.keys.reduce((a,k)=>a+(m[k]||0),0);
    if(z>top){top=z;answer=c;}
  }
  return answer;
}
const equal=(a,b)=>a?.cause===b?.cause&&a?.effect===b?.effect;
function fit(rows){
  const data=rows.map(({s,gold})=>{
    const choices=candidates(tokens(s)),target=choices.find(c=>equal(c.value,gold));
    if(!target)throw Error(s);
    return {choices,target};
  });
  let seed=145;
  const m={};
  for(let epoch=0;epoch<15;epoch++){
    for(let i=data.length-1;i>0;i--){
      seed=(Math.imul(1664525,seed)+1013904223)>>>0;
      const j=Math.floor(seed*(i+1)/4294967296);
      [data[i],data[j]]=[data[j],data[i]];
    }
    for(const {choices,target} of data){
      const guess=best(m,choices);
      if(guess===target)continue;
      for(const k of guess.keys)m[k]=(m[k]||0)-1;
      for(const k of target.keys)m[k]=(m[k]||0)+1;
    }
  }
  return m;
}
function extract(m,s){
  const w=tokens(s);
  return w.length>64?null:best(m,candidates(w)).value;
}
// Optional conservative policy, scored separately from the learned model.
function guarded(m,s){
  const w=tokens(s);
  if(w.some(t=>["ikke","usikkert","kanskje","neppe","muligens"].includes(t)))return null;
  return extract(m,s);
}
function probes(){
  return {
    hg:hg.filter(x=>x.split==="test").map(x=>row(x.parts)),
    known:[["Kraftig nedbør i fjellet","førte til","flom i dalen"],
      ["En ny jernbane","skapte","flere arbeidsplasser i regionen"],
      ["En feil i sikringsanlegget","utløste","lange køer på stasjonen"],
      ["Nye rutetider","ga","kortere ventetid for passasjerene"]].map(x=>row(x)),
    inverse:[["Bruddet på vannledningen","skyldtes","frost i jorda"],
      ["En rask økning i folketallet","var et resultat av","innflytting fra distriktene"],
      ["Sprekker i muren","oppstod på grunn av","rystelser fra tunnelen"],
      ["Raset ved elva","ble utløst av","langvarig regn"]].map(x=>row(x,true)),
    novel:[["Den nye fabrikken","la grunnlaget for","et større lokalsamfunn"],
      ["Lavere fraktpriser","banet vei for","økt eksport"],
      ["Stor tilflytting","brakte med seg","press på boligmarkedet"],
      ["Våte veier","var årsaken til","flere ulykker"]].map(x=>row(x)),
    negatives:["Nye skinner førte ikke til raskere tog","Veksten kom etter den store brannen",
      "Flommen utløste kanskje raset","Nye boliger og større parker",
      "Det er usikkert om uværet skapte skadene","Flommen skyldtes ikke snøsmeltingen",
      "Den nye skolen åpnet i september","Brannen kan ha utløst alarmen"].map(s=>({s,gold:null}))
  };
}
function score(fn){
  return Object.fromEntries(Object.entries(probes()).map(([name,rows])=>{
    const answers=rows.map(({s})=>fn(s));
    return [name,{n:rows.length,exact:rows.filter(({gold},i)=>equal(gold,answers[i])).length,
      abstained:answers.filter(x=>!x).length}];
  }));
}
function run(){
  const model=fit(training()),control=fit(training(false));
  return {model,guarded:score(s=>guarded(model,s)),results:score(s=>extract(model,s)),control:score(s=>extract(control,s)),
    previous:score(s=>previous.extract(frozen,s))};
}
if(require.main===module)console.log(JSON.stringify(run()));
module.exports={guarded,training,fit,extract,probes,run,norm};

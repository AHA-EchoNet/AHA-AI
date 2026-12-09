"use strict";
const hash=s=>require("node:crypto").createHash("sha256").update(s).digest("hex");
function source(id,context,first,second){
  const source_text=context+" "+first+" "+second;
  return {id,source_text,source_sha256:hash(source_text),candidates:[{
    insight:"En delt rapportstruktur kombinerer sammenlignbare nøkkeltall med rom for lokale forklaringer og avvik.",
    type:"tension",abstraction:"Knytter felles nøkkeltall i rapportene til lokalt rom for å forklare avvik i fritekst.",
    evidence:[{quote:first,role:"supports"},{quote:second,role:"supports"}],
    why_it_matters:"Ved utforming av rapporter kan felles nøkkeltall vurderes sammen med fleksible forklaringsfelt.",
    confidence:"medium",uncertainty:"Eksemplet alene dokumenterer ikke bedre resultater.",causal_status:"not_causal"
  }]};
}
function fixture(){
  const film=source("demo-film","I en oppdiktet filmproduksjon leverte kamerateam rapporter.",
    "Alle rapporter hadde de samme nøkkeltallene.",
    "Hvert lokalt team kunne i tillegg forklare avvik i et eget fritekstfelt.");
  const school=source("demo-school","I en oppdiktet skole leverte lærerteam evalueringsrapporter.",
    "Alle rapporter brukte felles nøkkeltall for sammenligning.",
    "Hvert lærerteam hadde et fritekstfelt for lokale forklaringer og avvik.");
  return {domains:{"demo-film":"film","demo-school":"pedagogikk"},
    fixture:{format:"aha-insight-bridge-input-v1",mode:"synthetic",sources:[film,school]}};
}
module.exports={fixture,hash};
if(require.main===module)console.log(JSON.stringify(fixture(),null,2));

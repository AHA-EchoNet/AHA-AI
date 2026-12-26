"use strict";
const groups={
 N:"kirke skole havn hus butikk gate by skog elv tog skip arbeid fabrikk museum teater konsert kino film lærer bok",
 B:"skrive lese lære arbeide bygge finne se gjøre bruke lage utvikle skape åpne forstå besøke vise fortelle forklare undersøke reise",
 V:"skriver leser lærer bygger reiser kjører spiser utvikler hjelper spiller selger kjøper beskriver forteller besøker viser åpner skaper bærer løper"
};
function check(g){
  const model=require("./academy-155.json"),{role}=require("./academy-lm-155.cjs");
  return Object.entries(groups).map(([expected,s])=>{
    const words=[...new Set(s.split(" "))],covered=words.filter(t=>model.roles[g.m.ids.get(t)]);
    return {expected,total:words.length,covered:covered.length,errors:covered.filter(t=>role(g,model,t)!==expected)};
  });
}
module.exports={check};

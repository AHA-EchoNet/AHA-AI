"use strict";

// Synthetic contrasts. The nouns, predicates and openings here are separate
// from the evaluation examples. No History Go or AHA prose is read by the fitter.
const subjects=[
  ["arket","er","tørt"],["brevet","var","langt"],["bildet","ble","solgt"],
  ["toget","har","stanset"],["skipet","hadde","seilt"],
  ["kartet","kan","brukes"],["stykket","skal","spilles"],["møtet","må","flyttes"],
  ["budet","kommer","tilbake"],["laget","reiser","videre"],
  ["publikum","venter","utenfor"],["vakten","jobber","alene"]
];
function trainingPairs(){
  const rows=[];
  for(const [s,v,tail] of subjects) {
    rows.push([s+" "+v+" "+tail+".",v+" "+s+" "+tail+"."]);
    const past=["var","ble","hadde"].includes(v);
    for(const front of [past?"da":"nå",past?"tidligere":"snart",past?"i går":"i morgen","på lørdag","etter lunsj","ved daggry"]) {
      rows.push([front+" "+v+" "+s+" "+tail+".",front+" "+s+" "+v+" "+tail+"."]);
    }
    for(const adv of ["ikke","aldri","alltid"]) {
      for(const prefix of ["","hun sier at ","vi ser at ","han spør om ","de drar hvis "]) {
        const main=prefix+s+" "+v+" "+adv+" "+tail+".";
        const embedded=prefix+s+" "+adv+" "+v+" "+tail+".";
        rows.push(prefix?[embedded,main]:[main,embedded]);
      }
    }
  }
  return rows;
}
module.exports={trainingPairs};

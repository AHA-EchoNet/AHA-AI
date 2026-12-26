"use strict";
const {analyze}=require("./academy-lm-156.cjs");
const pairs=[
 ["lærer","en lærer kommer","hun lærer norsk"],
 ["reiser","mange reiser begynner her","vi reiser i morgen"],
 ["arbeider","en arbeider venter","han arbeider hjemme"],
 ["møter","flere møter ble avlyst","her møter vi venner"],
 ["viser","disse viser er gamle","hun viser vei"],
 ["skriver","en skriver ved hoffet","jeg skriver nå"],
 ["bruker","en bruker av tjenesten","du bruker tid"],
 ["bygger","en bygger av broer","de bygger hus"],
 ["taler","en taler på scenen","nå taler han"],
 ["ringer","to ringer av gull","hun ringer ofte"],
 ["tegner","en dyktig tegner","barnet tegner hus"],
 ["handler","en lokal handler","saken handler om kunst"]
];
function check(g){
  const rows=[];
  for(const [word,n,v]of pairs)for(const [text,expected]of [[n,"N"],[v,"V"]]){
    const t=analyze(g,text).find(t=>t.word===word);
    rows.push({...t,expected});
  }
  return {n:rows.length,before:rows.filter(t=>t.base===t.expected).length,after:rows.filter(t=>t.role===t.expected).length,misses:rows.filter(t=>t.role!==t.expected)};
}
module.exports={check};

"use strict";
const {sentences}=require("./academy-lm-150.cjs");
// Editorial noun inventory. Pair counts and anchor links are learned separately.
const nouns=new Set(("byvekst byhistorie handel transport sjøfart havn havnen skip sjøfolk verftet sjøfarten skipsbygging varer passasjerer gods post reisende stasjonen jernbanen tog tjenester arbeidere arbeid industri fabrikker fabrikken fabrikk produksjon råvarer maskiner vannkraft sagbruk treforedling industriarbeid bedrifter arbeiderboliger bygg boliger bebyggelse skole utdanning barn elever undervisning skolen kirke kirken kirkegården kirkegård prest gudstjenester religion tro middelalder kloster makt gravplass gravplasser gravminner minne minner gravlegging kultur historie kunst arkitektur museum museet samlinger kunstnere litteratur bøker musikk dans teater scene skuespillere ballett publikum konserter forestillinger kino film band utøvere arrangementer idrett fotball lek fritid natur landskap turisme skog jordbruk fiske jordbruket elven vann mat marked byen byliv politikk demokrati samfunn kunnskap forskning helse omsorg sykehus").split(" "));
function fit(docs){
  const pairs=new Map();
  for(const doc of docs){
    const unique=new Set();
    for(const w of sentences(doc)){
      for(let i=1;i<w.length-1;i++){
        const a=w[i-1],b=w[i+1];
        if(w[i]==="og"&&a!==b&&nouns.has(a)&&nouns.has(b))unique.add(a+" "+b);
      }
    }
    for(const k of unique)pairs.set(k,1+(pairs.get(k)||0));
  }
  return {version:153,documents:docs.length,pairs:[...pairs].map(([k,n])=>[...k.split(" "),n])};
}
if(require.main===module)console.log(JSON.stringify(fit(require("./academy-data-151.cjs").training().docs)));
module.exports={fit};

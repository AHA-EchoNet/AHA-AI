"use strict";
const {words,sentences}=require("./academy-lm-150.cjs");
const base=require("./academy-lm-151.cjs"),lm=require("./academy-lm-152.cjs");
// The first word after a boundary gets no prior sentence in 15.1.
// Compare the same association scorer with the last four vs 32 background words.
function retrieval(model,docs){
  const pairs=docs.map(sentences).filter(([a,b])=>a?.length>=6&&b?.length>=6);
  const summary={n:pairs.length};
  for(const limit of [4,32]){
    let correct=0,ties=0,correctNoRepeat=0,tiesNoRepeat=0;
    pairs.forEach(([a,b],i)=>{
      const other=pairs[(i+1)%pairs.length][1];
      const p=lm.profile(model,a.join(" "),limit);
      const score=s=>lm.relevance(model,p,s);
      const delta=score(b)-score(other);
      correct+=Number(delta>0);ties+=Number(!delta);
      const unique=s=>s.filter(w=>!a.includes(w));
      const d=score(unique(b))-score(unique(other));
      correctNoRepeat+=Number(d>0);tiesNoRepeat+=Number(!d);
    });
    summary[limit]={correct,ties,correctNoRepeat,tiesNoRepeat};
  }
  return summary;
}
const topics=[
 ["jernbanen stasjonen tog",/^(jernban|stasjon|tog|skinne|godstog|passasjer|perrong|lokomotiv|banen|reisende|gods)/],
 ["kirken kirkegård prest",/^(kirke|kyrkje|prest|menighet|grav|alter|krist|gudstjeneste|kloster|biskop)/],
 ["film kino publikum",/^(kino|film|lerret|visning|kinematograf|saler)/],
 ["teater scene skuespillere",/^(teater|teatr|scene|skuespill|drama|forestilling|oppsetning|revy)/],
 ["fabrikk industri arbeidere",/^(fabrikk|industri|arbeider|produksjon|verksted|maskin|kraft|råvare|spinneri)/],
 ["havn skip sjøfart",/^(havn|skip|sjø|båt|kai|maritim|kyst|seil|fartøy|toll)/]
];
function probe(model){
  const rows=[];
  const original=Array.from({length:20},(_,i)=>base.generate(model.m,"stedet",152+i));
  for(const [bg,match] of topics){
    const samples=original.map((_,i)=>lm.generate(model,"stedet",152+i,bg));
    function measure(list){
      let outputs=0,hits=0,indirect=0,mixed=0;
      for(const r of list){
        if(!r.text)continue;
        outputs++;
        const w=words(r.text).slice(1);
        const yes=w.some(t=>match.test(t));
        hits+=Number(yes);
        indirect+=Number(w.some(t=>match.test(t)&&!words(bg).includes(t)));
        mixed+=Number(yes&&topics.some(([,rx])=>rx!==match&&w.some(t=>rx.test(t))));
      }
      return {outputs,hits,indirect,mixed};
    }
    rows.push({bg,previous:measure(original),current:measure(samples)});
  }
  return rows;
}
function evaluate(model){
  const {train,...sets}=require("./academy-data-148.cjs").load();
  const extra=require("./academy-holdout-149.cjs").collect();
  if(extra.digest!==require("./academy-holdout-149.json").digest)throw Error("Sources changed");
  return {original:retrieval(model,Object.values(sets).flat()),extra:retrieval(model,extra.docs),
    strict:retrieval(model,extra.strict),topics:probe(model)};
}
if(require.main===module)console.log(JSON.stringify(evaluate(lm.open(base.open())),null,2));
module.exports={evaluate,topics};

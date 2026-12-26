"use strict";
const lm=require("./academy-lm-150.cjs");
function predict(m,docs){
  let tokens=0,known=0,hits=0,base=0,loss=0,prior=0;
  const common=m.counts.indexOf(Math.max(...m.counts.slice(3)));
  for(const doc of docs)for(const s of lm.sentences(doc)){
    const h=[2];
    for(const word of s){
      const y=m.ids.get(word)??1;
      tokens++;
      if(y!==1){
        const p=lm.distribution(m,h);
        let best=3;
        for(let i=4;i<p.length;i++)if(p[i]>p[best])best=i;
        hits+=Number(best===y);base+=Number(common===y);known++;
        loss-=Math.log2(p[y]/(1-p[0]-p[1]));
        prior-=Math.log2(m.counts[y]/(m.total-m.counts[0]-m.counts[1]));
      }
      h.push(y);
    }
  }
  return {documents:docs.length,tokens,known,base,hits,bits:+(loss/known).toFixed(4),baseBits:+(prior/known).toFixed(4)};
}
function spans(tokens){return tokens.slice(5).map((_,i)=>tokens.slice(i,i+6).join(" "));}
function evaluate(m){
  const {train,...sets}=require("./academy-data-148.cjs").load();
  const extra=require("./academy-holdout-149.cjs").collect();
  if(extra.digest!==require("./academy-holdout-149.json").digest)throw Error("Holdout changed");
  const all=train.flatMap(lm.sentences),seen=new Set(all.map(s=>s.join(" ")));
  const six=new Set(all.flatMap(spans));
  const free=[],guided=[],paragraphs=new Set();
  for(let i=0;i<25;i++)for(const topic of Object.keys(lm.topics)){
    const seed=150+free.length;
    const rows=lm.guided(m,topic,seed);
    paragraphs.add(rows.join(" "));
    guided.push(...rows);
    free.push(lm.free(m,"stedet",seed));
  }
  function stats(sentences){
    const rows=sentences.map(lm.words),windows=rows.flatMap(spans);
    return {sentences:rows.length,unique:new Set(sentences).size,
      identical:rows.filter(s=>seen.has(s.join(" "))).length,
      spans:windows.length,shared:windows.filter(s=>six.has(s)).length};
  }
  return {vocabulary:m.vocab.length-3,contexts:m.rows.size,original:predict(m,Object.values(sets).flat()),
    extra:predict(m,extra.docs),free:{...stats(free.map(x=>x.text)),ended:free.filter(x=>x.ended).length},
    guided:{...stats(guided),uniqueParagraphs:paragraphs.size}};
}
if(require.main===module)console.log(JSON.stringify(evaluate(lm.unpack(require("./academy-150.json"))),null,2));
module.exports={evaluate};

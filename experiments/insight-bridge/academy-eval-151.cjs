"use strict";
const old=require("./academy-lm-150.cjs"),next=require("./academy-lm-151.cjs");
function prepare(m){
  const common=m.counts.indexOf(Math.max(...m.counts.slice(3)));
  return {m,common,h:[2]};
}
// Any word absent from the shortest row receives the same rescaling of
// its prior. Therefore the maximum is among its entries or the unigram leader.
function predict({m,common,h}){
  const rows=[];
  for(let i=1;i<=Math.min(h.length,4);i++){
    const row=m.rows.get(h.slice(-i).join("."));
    if(!row)break;
    rows.push(row);
  }
  if(!rows.length)return m.vocab[common];
  let best=common,max=-1;
  for(const id of [common,...rows[0].counts.keys()]){
    if(id<3)continue;
    let p=m.counts[id]/m.total;
    for(const row of rows){
      const prior=1+row.counts.size*2;
      p=(p*prior+(row.counts.get(id)||0))/(prior+row.sum);
    }
    if(p>max||p===max&&id<best){max=p;best=id;}
  }
  return m.vocab[best];
}
function score(a,b,docs){
  const stats={docs:docs.length,total:0,known:[0,0],hits:[0,0],shared:0,sharedHits:[0,0]};
  const models=[prepare(a),prepare(b)];
  for(const doc of docs)for(const s of old.sentences(doc)){
    for(const obj of models)obj.h=[2];
    for(const word of s){
      stats.total++;
      const shared=models.every(o=>o.m.ids.has(word));
      stats.shared+=Number(shared);
      models.forEach((o,j)=>{
        const id=o.m.ids.get(word)??1;
        if(id!==1){
          stats.known[j]++;
          const hit=Number(predict(o)===word);
          stats.hits[j]+=hit;
          if(shared)stats.sharedHits[j]+=hit;
        }
        o.h.push(id);
      });
    }
  }
  return stats;
}
function windows(s,n){return s.slice(n-1).map((_,i)=>s.slice(i,i+n).join(" "));}
function quality(rows,train){
  const out=rows.filter(r=>r.text).map(r=>old.words(r.text));
  const seen=new Set(train.map(s=>s.join(" ")));
  const stats={attempts:rows.length,produced:out.length,unique:new Set(out.map(s=>s.join(" "))).size,
    identical:out.filter(s=>seen.has(s.join(" "))).length,
    repeatedPairs:out.filter(s=>new Set(windows(s,2)).size<windows(s,2).length).length};
  for(const n of [2,6]){
    const known=new Set(train.flatMap(s=>windows(s,n)));
    const spans=out.flatMap(s=>windows(s,n));
    stats["grams"+n]={total:spans.length,seen:spans.filter(w=>known.has(w)).length};
  }
  return stats;
}
const prompts=["stedet","byen","kirken","bygningen","museet","i dag","ved elva","teksten","historien om","jernbanen"];
function evaluate(){
  const {train,...sets}=require("./academy-data-148.cjs").load();
  const extra=require("./academy-holdout-149.cjs").collect();
  if(extra.digest!==require("./academy-holdout-149.json").digest)throw Error("Wrong holdout");
  const a=old.unpack(require("./academy-150.json")),b=next.open();
  const training=require("./academy-data-151.cjs").training().docs.flatMap(old.sentences);
  const sample=fn=>quality(Array.from({length:100},(_,i)=>fn(prompts[i%10],150+i)),training);
  return {vocabulary:b.vocab.length-3,contexts:b.rows.size,
    original:score(a,b,Object.values(sets).flat()),extra:score(a,b,extra.docs),
    previous:sample((s,i)=>old.free(a,s,i)),current:sample((s,i)=>next.generate(b,s,i))};
}
if(require.main===module)console.log(JSON.stringify(evaluate(),null,2));
module.exports={evaluate,score,predict,prepare,prompts};

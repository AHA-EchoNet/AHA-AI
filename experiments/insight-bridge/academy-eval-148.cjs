"use strict";
const {load,alphabet} = require("./academy-data-148.cjs");
const lm = require("./academy-lm-148.cjs");
const old = require("./academy-lm-147.cjs");
const oldModel = old.unpack(require("./academy-147.json").weights);
const encode = text => Array.from(text,c=>alphabet.indexOf(c));
const round = n => +n.toFixed(4);

// All three systems start at exactly the same target. Left pad the longer context.
function score(model,docs,networkOnly=false) {
  let loss=0, hits=0, n=0;
  for (const text of docs) for (let i=12;i<text.length;i++) {
    const p=lm.predict(model,text.slice(Math.max(0,i-lm.K),i),networkOnly);
    const k=alphabet.indexOf(text[i]);
    loss-=Math.log2(p[k]);
    hits+=Number(p.indexOf(Math.max(...p))===k);
    n++;
  }
  return {n,bits:round(loss/n),hits};
}

const words = text => text.match(/[a-zæøå]+/g)||[];
function sequences(text,n) {
  const tokens=words(text);
  return tokens.slice(n-1).map((_,i)=>tokens.slice(i,i+n).join(" "));
}
function sampleStats(text,train) {
  const vocab=new Set(train.flatMap(words));
  const tokens=words(text).filter(w=>w.length>=3);
  const result={words:tokens.length,known:tokens.filter(w=>vocab.has(w)).length,
    distinct:new Set(tokens).size};
  for (const n of [2,8]) {
    const seen=new Set(train.flatMap(doc=>sequences(doc,n)));
    const seq=sequences(text,n);
    result["grams"+n]={n:seq.length,seen:seq.filter(s=>seen.has(s)).length};
  }
  return result;
}

// Same words in each pair, only their order changes. Small diagnostics, not a grammar grade.
const pairs=[
  ["i dag","ligger kirken","kirken ligger","ved veien"],
  ["i dag","står huset","huset står","tomt"],
  ["her","går veien","veien går","over elva"],
  ["her","lå skolen","skolen lå","før"],
  ["senere","ble bygningen","bygningen ble","revet"],
  ["derfor","ble stedet","stedet ble","kjent"],
  ["den gangen","var det","det var","en park her"],
  ["etter krigen","fikk byen","byen fikk","en ny skole"],
  ["kirken","er ikke","ikke er","åpen"],
  ["bygningen","ble ikke","ikke ble","revet"],
  ["de","har ikke","ikke har","flyttet"],
  ["museet","var ikke","ikke var","ferdig"],
  ["vi venter fordi kirken","ikke er","er ikke","åpen"],
  ["vi er glade fordi bygningen","ikke ble","ble ikke","revet"],
  ["vi blir her fordi de","ikke har","har ikke","flyttet"],
  ["vi ventet fordi museet","ikke var","var ikke","ferdig"]
];
function grammar(loss) {
  const decisions=pairs.map(([start,a,b,end])=>{
    const cost=order=>loss("",[start,order,end].join(" ")+".");
    return cost(a)<cost(b);
  });
  return {n:pairs.length,hits:decisions.filter(Boolean).length,
    inversion:decisions.slice(0,8).filter(Boolean).length,
    main:decisions.slice(8,12).filter(Boolean).length,sub:decisions.slice(12).filter(Boolean).length};
}

// Compare a fixed second sentence prefix with its own vs another document's history.
function continuity(loss,docs) {
  const examples=docs.map(text=>text.split(/(?<=[.!?]) +/))
    .filter(([a,b])=>a.length>=32 && b?.length>=25);
  let hits=0,ties=0,delta=0;
  examples.forEach(([a,b],i)=>{
    const other=examples[(i+1)%examples.length][0];
    const target=b.slice(0,24);
    const diff=loss(other+" ",target)-loss(a+" ",target);
    hits+=Number(diff>0); ties+=Number(diff===0); delta+=diff;
  });
  return {n:examples.length,hits,ties,meanBitGain:round(delta/examples.length)};
}
function evaluate(model) {
  const {train,...sets}=load();
  const scores={};
  const trained=new Set(train.flatMap(doc=>sequences(doc,5)));
  const isolated=Object.values(sets).flat().filter(doc=>sequences(doc,5).every(span=>!trained.has(span)));
  for (const [name,docs] of Object.entries({...sets,isolated})) {
    scores[name]={documents:docs.length,previous:old.score(oldModel,docs.map(encode)),
      network:score(model,docs,true),current:score(model,docs)};
  }
  const diagnostics={};
  for (const key of ["previous","current"]) {
    const baseline=key==="previous";
    const loss=(ctx,target)=>{
      let value=0;
      for (const c of target) {
        const p=baseline ? old.step(oldModel,encode(ctx.slice(-12).padStart(12)),12) : lm.predict(model,ctx);
        value-=Math.log2(p[alphabet.indexOf(c)]);
        ctx+=c;
      }
      return value;
    };
    const seeds=[147,148,149,150,151];
    const samples=seeds.map(seed=>{
      const sample=(baseline?old:lm).generate(baseline?oldModel:model,"historien om ",10000,lm.random(seed));
      return {seed,...sampleStats(sample,train)};
    });
    const totals={words:0,known:0,bigrams:0,seenBigrams:0,eightGrams:0,seenEightGrams:0};
    for (const sample of samples) {
      totals.words+=sample.words;
      totals.known+=sample.known;
      totals.bigrams+=sample.grams2.n;
      totals.seenBigrams+=sample.grams2.seen;
      totals.eightGrams+=sample.grams8.n;
      totals.seenEightGrams+=sample.grams8.seen;
    }
    diagnostics[key]={samples,totals,grammar:grammar(loss),
      continuity:continuity(loss,Object.values(sets).flat())};
  }
  return {characters:train.join("").length,weights:lm.SIZE,contexts:model.table.size,scores,diagnostics};
}
if (require.main===module) console.log(JSON.stringify(evaluate(lm.unpack(require("./academy-148.json"))),null,2));
module.exports={evaluate,score,sampleStats};

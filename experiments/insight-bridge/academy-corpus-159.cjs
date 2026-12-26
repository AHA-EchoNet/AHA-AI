"use strict";
const {words,sentences}=require("./academy-lm-150.cjs");
const {places,normalize}=require("./academy-data-148.cjs");
const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
function collect(){
  const previous=require("./academy-roles-155.cjs").training();
  const seen=new Set(previous.docs.flatMap(sentences).map(w=>w.join(" ")));
  const extra=[],sources=[];
  for(const row of places.filter(r=>!r.test)){
    const raw=fs.readFileSync(path.join(process.env.HISTORY_GO_ROOT,row.path));
    if(crypto.createHash("sha1").update("blob "+raw.length+"\0").update(raw).digest("hex")!==row.sha)throw Error("Source changed");
    const f=JSON.parse(raw).fagverk;
    if(f?.status!=="curated")continue;
    const before=extra.length;
    for(const t of [...(f.guiding_questions||[]),...(f.observable_traces||[]).flatMap(x=>[x.observation,x.interpretation_boundary])]){
      if(typeof t!=="string")continue;
      for(const w of sentences(t)){
        const key=w.join(" ");
        if(w.length>=6&&!seen.has(key)){seen.add(key);extra.push(key+".")}
      }
    }
    if(extra.length>before)sources.push({path:row.path,sha:row.sha,count:extra.length-before});
  }
  // Normalize consistently and deduplicate whole documents after normalization.
  const clean=t=>normalize(t).replace(/\s+/g," ").trim();
  const docs=[...new Set(previous.docs.concat(extra).map(clean).filter(t=>t.length>=30))];
  const hold=require("./academy-holdout-149.cjs").collect();
  if(hold.digest!==require("./academy-holdout-149.json").digest)throw Error("Holdout changed");
  const grams=new Set();
  function five(t){const w=words(t);return w.slice(4).map((_,i)=>w.slice(i,i+5).join(" "))}
  for(const t of docs)for(const key of five(t))grams.add(key);
  const test=hold.strict.map(clean).filter(t=>t.length>=30&&!five(t).some(k=>grams.has(k)));
  if(!test.length)throw Error("No strict holdout");
  const meta={version:159,previousDocuments:previous.docs.length,added:extra.length,addedWords:words(extra.join(" ")).length,documents:docs.length,characters:docs.reduce((s,t)=>s+t.length,0),testDocuments:test.length,testCharacters:test.reduce((s,t)=>s+t.length,0),holdoutDigest:hold.digest,trainDigest:crypto.createHash("sha256").update(JSON.stringify(docs)).digest("hex"),testDigest:crypto.createHash("sha256").update(JSON.stringify(test)).digest("hex"),sources};
  return {docs,test,meta};
}
if(require.main===module){const {docs,test,meta}=collect();if(process.argv[2]==="--private")process.stdout.write(JSON.stringify({docs,test,meta}));else console.log(JSON.stringify(meta,null,2))}
module.exports={collect};

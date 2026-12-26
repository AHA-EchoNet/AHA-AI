"use strict";
// Additional evaluation only. No candidate text or text features are written.
const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
const {places,normalize,load}=require("./academy-data-148.cjs");
const ctx=require("./academy-context-149.cjs");
const order=require("./academy-order-149.cjs");
const {suggest}=require("./academy-lm-149.cjs");
const {propose}=require("./academy-paragraph-149.cjs");
const manifestSha="66017df472d03f72beb4793e2b6bd17b141e23b8";

function sequences(t){
  const words=t.match(/[a-zæøå]+/g)||[];
  return words.slice(4).map((_,i)=>words.slice(i,i+5).join(" "));
}
function collect(){
  const root=process.env.HISTORY_GO_ROOT;
  const raw=fs.readFileSync(path.join(root,"data/places/manifest.json"));
  if(crypto.createHash("sha1").update("blob "+raw.length+"\0").update(raw).digest("hex")!==manifestSha)
    throw Error("Unexpected History-Go manifest");
  const first=new Set(places.slice(0,340).map(row=>row.path));
  const remaining=JSON.parse(raw).files.map(p=>"data/"+p).filter(p=>!first.has(p));
  // Exclude every candidate inspected for 14.8, including discarded duplicates.
  const blocked=new Set([...first,...remaining.slice(20,900)]);
  const candidates=remaining.filter(p=>!blocked.has(p));
  if(candidates.length!==332 || !places.every(r=>blocked.has(r.path))) throw Error("Split changed");
  const key=t=>normalize(t).replace(/[^a-zæøå0-9]+/g," ").trim();
  const ids=new Set(),texts=new Set(),seen=new Set();
  for(const doc of Object.values(load()).flat()) for(const s of sequences(doc)) seen.add(s);
  function read(p){
    const full=path.resolve(root,p);
    if(!full.startsWith(path.resolve(root)+path.sep)) throw Error("Bad path");
    return JSON.parse(fs.readFileSync(full,"utf8"));
  }
  for(const p of blocked){
    const {id,desc}=read(p);
    ids.add(id); texts.add(key(desc));
  }
  const docs=[],strict=[],signature=crypto.createHash("sha256");
  for(const p of candidates){
    const {id,desc}=read(p);
    if(!id || typeof desc!=="string" || ids.has(id) || texts.has(key(desc)) || key(desc).split(" ").length<10)continue;
    ids.add(id);texts.add(key(desc));
    signature.update(JSON.stringify([p,id,desc])+"\n");
    const t=normalize(desc);
    docs.push(t);
    if(!sequences(t).some(s=>seen.has(s)))strict.push(t);
  }
  return {docs,strict,digest:signature.digest("hex")};
}
function assess(docs){
  const paragraphs={n:0,base:0,ranked:0,unstable:0};
  for(const [a,b,c] of order.triples(docs)){
    const xs=[a,c,b];
    const flip=propose(xs),forward=propose([a,b,c]);
    paragraphs.n++;
    paragraphs.base+=Number(propose(xs,ctx.characterGain).order[1]===2);
    paragraphs.ranked+=Number(flip.order[1]===2);
    paragraphs.unstable+=Number(flip.order[1]===forward.order[1]);
  }
  const sentences=docs.flatMap(t=>t.split(/(?<=[.!?]) +/)).filter(s=>s.endsWith("."));
  return {documents:docs.length,continuity:ctx.benchmark(docs),paragraphs,
    sourceSentences:sentences.length,suggestions:sentences.filter(s=>suggest(s).changed).length};
}
function audit(){
  const {docs,strict,digest}=collect();
  return {manifestSha,digest,candidates:332,all:assess(docs),noSharedFiveWords:assess(strict)};
}
if(require.main===module) console.log(JSON.stringify(audit(),null,2));
module.exports={audit};

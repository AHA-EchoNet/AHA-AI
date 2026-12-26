"use strict";
const {words,sentences}=require("./academy-lm-150.cjs");
const st=require("./academy-structure-154.cjs");
function training(){
  const {docs}=st.training(),seen=new Set(docs.flatMap(sentences).map(w=>w.join(" ")));
  const sources=[],extra=[];
  for(const {path,sha,test} of require("./academy-data-148.cjs").places){
    if(test)continue;
    const f=JSON.parse(require("fs").readFileSync(require("path").join(process.env.HISTORY_GO_ROOT,path))).fagverk;
    if(f?.status!=="curated")continue;
    const before=extra.length;
    for(const s of [f.intro,...(f.lenses||[]).flatMap(l=>[l.prompt,l.evidence])]){
      if(typeof s!=="string")continue;
      for(const w of sentences(s)){
        const key=w.join(" ");
        if(w.length>=5&&!seen.has(key)){extra.push(key);seen.add(key)}
      }
    }
    if(extra.length>before)sources.push({path,sha,count:extra.length-before});
  }
  return {docs:docs.concat(extra),added:extra.length,addedWords:words(extra.join(" ")).length,sources};
}
function fit(m,{docs,added,addedWords,sources}){
  const bins=new Map();
  for(const doc of docs)for(const w of sentences(doc))w.forEach((t,i)=>{
    const id=m.ids.get(t);
    if(!(id>=3)||st.tag(t)!=="X")return;
    const row=bins.get(id)||[0,0,0],prev=st.tag(w[i-1]||"");
    if(["I","M"].includes(prev))row[0]++;
    if(["P","D","J"].includes(prev))row[1]++;
    if(i===1&&["R","A","X"].includes(prev)&&/er$/.test(t))row[2]++;
    bins.set(id,row);
  });
  const roles={};
  for(const [id,row] of bins){
    const best=Math.max(...row);
    if(best>=3&&best*3>=2*row.reduce((a,b)=>a+b))roles[id]="BNV"[row.indexOf(best)];
  }
  return {version:155,documents:docs.length,added,addedWords,roles,sources};
}
if(require.main===module)console.log(JSON.stringify(fit(require("./academy-lm-151.cjs").open(),training())));
module.exports={fit,training};

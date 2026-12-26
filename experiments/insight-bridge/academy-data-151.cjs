"use strict";
const {places,load}=require("./academy-data-148.cjs");
const {readFileSync}=require("node:fs");
const {join}=require("node:path");
const {createHash}=require("node:crypto");
const books=[
  {
    "path": "akademi/skrivekunst/fag/historieskriving/handbok.md",
    "sha": "a3f74a02cd2e3b0a185422823ecdb43862cfb15e"
  },
  {
    "path": "akademi/skrivekunst/fag/journalistikk/handbok.md",
    "sha": "fd2cad7103e2f678212eced9c91469af069f9409"
  },
  {
    "path": "akademi/skrivekunst/fag/skrivekunst/handbok.md",
    "sha": "5d9cd4593ba796c6ff5e9e1e63bd315348422bf9"
  },
  {
    "path": "akademi/skrivekunst/fag/retorikk/handbok.md",
    "sha": "085c7053a55f694182ae87ba8ec37ca21314b6db"
  }
];
function training(){
  // The 14.8 loader verifies all History Go files against the pinned manifests.
  const base=load().train;
  const docs=new Set(),counts={};
  function add(s,kind){
    if(typeof s!=="string")throw Error("Text expected");
    const text=s.normalize("NFC").toLowerCase().replace(/[ü]/g,"u")
      .replace(/[éèêë]/g,"e").replace(/[ãâáà]/g,"a").replace(/[óòôõ]/g,"o")
      .replace(/[íìî]/g,"i").replace(/ç/g,"c").replace(/\s+/g," ").trim();
    if(!text || docs.has(text))return;
    docs.add(text);counts[kind]=(counts[kind]||0)+1;
  }
  for(const t of base) add(t,"original");
  for(const row of places.filter(r=>!r.test)){
    const d=JSON.parse(readFileSync(join(process.env.HISTORY_GO_ROOT,row.path)));
    add(d.popupDesc,"expanded");
    if(d.fagverk?.status==="curated")add(d.fagverk.article.join(" "),"articles");
  }
  for(const {path,sha}of books){
    const raw=readFileSync(join(process.env.AHA_ROOT,path));
    if(createHash("sha1").update("blob "+raw.length+"\0").update(raw).digest("hex")!==sha)throw Error("Changed handbook "+path);
    add(raw.toString().split(/\r?\n/).filter(line=>!/^\s*[#|>]/.test(line)&&!line.includes("http"))
      .map(s=>s.replace(/^\d+\. /,"")).join(" "),"books");
  }
  return {docs:[...docs],counts};
}
module.exports={training};

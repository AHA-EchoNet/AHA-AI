"use strict";
const {brotliCompressSync,brotliDecompressSync} = require("node:zlib");
const {createHash} = require("node:crypto");
const {alphabet,normalize,load} = require("./academy-data-148.cjs");
const N = alphabet.length, K = 32, D = 40, M = 512, ORDER = 9;
const OUTPUT = K*N + M, SIZE = (OUTPUT+N)*D;
function random(seed) {
  return () => (seed = (Math.imul(seed,1664525)+1013904223)>>>0)/4294967296;
}

// Within-word byte pair encoding over the normalized character alphabet.
function merge(tokens, pair) {
  const out = [];
  for (let i=0; i<tokens.length; i++) {
    if (i+1<tokens.length && tokens[i]+" "+tokens[i+1]===pair) out.push(tokens[i]+tokens[++i]);
    else out.push(tokens[i]);
  }
  return out;
}
function learn(docs, limit=M) {
  const counts = new Map();
  for (const doc of docs) for (const word of doc.match(/[a-zæøå]+/g)||[])
    counts.set(word,(counts.get(word)||0)+1);
  const words = [...counts].map(([word,n])=>({tokens:[...word],n}));
  const pairs = [];
  while (pairs.length<limit) {
    const freq = new Map();
    for (const {tokens,n} of words) for (let i=1;i<tokens.length;i++) {
      const key = tokens[i-1]+" "+tokens[i];
      freq.set(key,(freq.get(key)||0)+n);
    }
    let best, max=1;
    for (const [key,n] of freq) if (n>max) { best=key; max=n; }
    if (!best) break;
    pairs.push(best);
    for (const w of words) w.tokens=merge(w.tokens,best);
  }
  return pairs;
}
// Segment just the visible word prefix. Never tokenize the unseen target.
function feature(pairs) {
  const ranks = new Map(pairs.map((p,i)=>[p,i]));
  const terminal = new Map(pairs.map((p,i)=>[p.replace(" ",""),i]));
  const cache = new Map();
  return context => {
    const word = context.match(/[a-zæøå]+$/)?.[0]||"";
    if (word.length<2) return -1;
    if (cache.has(word)) return cache.get(word);
    let tokens=[...word];
    for (;;) {
      let best=Infinity;
      for (let i=1;i<tokens.length;i++) {
        const rank = ranks.get(tokens[i-1]+" "+tokens[i]);
        if (rank<best) best=rank;
      }
      if (!Number.isFinite(best)) break;
      const pair=pairs[best];
      tokens=merge(tokens,pair);
    }
    // Resolve overlapping pairs such as aa in aaa by the actual terminal token.
    const last=terminal.get(tokens.at(-1))??-1;
    if (cache.size>60000) cache.clear();
    cache.set(word,last);
    return last;
  };
}

function neural(w, s, i, unit, rate=0) {
  const h=new Float64Array(D), p=new Float64Array(N);
  for (let j=0;j<K+(unit>=0);j++) {
    const row=D*(j===K ? K*N+unit : N*j+s[i-j-1]);
    for (let d=0;d<D;d++) h[d]+=w[row+d];
  }
  for (let d=0;d<D;d++) h[d]=Math.tanh(h[d]);
  let sum=0;
  for (let k=0;k<N;k++) {
    let z=0;
    for (let d=0;d<D;d++) z+=w[(OUTPUT+k)*D+d]*h[d];
    sum+=p[k]=Math.exp(z);
  }
  for (let k=0;k<N;k++) p[k]/=sum;
  if (rate) {
    const dh=new Float64Array(D);
    for (let k=0;k<N;k++) {
      const a=rate*(Number(k===s[i])-p[k]);
      for (let d=0;d<D;d++) {
        const offset=(OUTPUT+k)*D+d;
        dh[d]+=a*w[offset];
        w[offset]+=a*h[d];
      }
    }
    for (let j=0;j<K+(unit>=0);j++) {
      const row=D*(j===K ? K*N+unit : N*j+s[i-j-1]);
      for (let d=0;d<D;d++) w[row+d]+=dh[d]*(1-h[d]*h[d]);
    }
  }
  return p;
}

// Keep repeated contexts only, with sparse next-character counts.
function statistics(docs) {
  const table=[];
  for (let n=1;n<=ORDER;n++) {
    const rows=new Map();
    for (const text of docs) for (let i=n;i<text.length;i++) {
      const ctx=text.slice(i-n,i);
      if (!rows.has(ctx)) rows.set(ctx,new Map());
      const row=rows.get(ctx), k=alphabet.indexOf(text[i]);
      row.set(k,(row.get(k)||0)+1);
    }
    for (const [ctx,row] of rows) {
      const total=[...row.values()].reduce((a,b)=>a+b,0);
      if (total>=2) table.push([ctx,...[...row].flat()]);
    }
  }
  return table;
}
// The alphabet excludes tabs and newlines. Store alternating symbol IDs
// and counts as code units, offset past control characters.
function packRows(rows) {
  rows.sort(([a],[b])=>a<b?-1:a>b?1:0);
  const lines=rows.map(([ctx,...row])=>{
    if (row.some(n=>n+32>=0xd800)) throw Error("Count exceeds compact format");
    return ctx+"\t"+String.fromCharCode(...row.map(n=>n+32));
  });
  return brotliCompressSync(lines.join("\n")).toString("base64");
}
function unpackRows(encoded) {
  const raw=brotliDecompressSync(Buffer.from(encoded,"base64"),{maxOutputLength:32<<20});
  return new Map(raw.toString("utf8").split("\n").map(line=>{
    const [ctx,row]=line.split("\t");
    return [ctx,Array.from(row,c=>c.charCodeAt(0)-32)];
  }));
}
const encode = text => Array.from(text,c=>alphabet.indexOf(c));
function train(docs) {
  const rng=random(148), pairs=learn(docs), unit=feature(pairs);
  const weights=Float64Array.from({length:SIZE},()=>.09*(rng()-.5));
  const samples=docs.map(text=>{
    const s=encode(" ".repeat(K)+text);
    return {s,units:Array.from(text,(_,i)=>unit(text.slice(Math.max(0,i-K),i)))};
  });
  for (let epoch=0;epoch<9;epoch++) {
    for (let i=samples.length-1;i>0;i--) {
      const j=Math.floor(rng()*(i+1));
      [samples[i],samples[j]]=[samples[j],samples[i]];
    }
    for (const {s,units} of samples) for (let i=K;i<s.length;i++)
      neural(weights,s,i,units[i-K],.008/(1+.32*epoch));
  }
  const bytes=Buffer.alloc(SIZE*2);
  weights.forEach((v,i)=>bytes.writeInt16LE(Math.round(v*8192),2*i));
  const table=statistics(docs);
  const data={version:148,pairs,weights:bytes.toString("base64"),
    counts:packRows(table)};
  return {...data,sha256:digest(data)};
}
function digest(data) {
  return createHash("sha256").update(JSON.stringify(data)).digest("hex");
}
function unpack({sha256,...data}) {
  if (data.version!==148 || digest(data)!==sha256) throw Error("Checkpoint mismatch");
  const bytes=Buffer.from(data.weights,"base64");
  if (bytes.length!==SIZE*2 || data.pairs.length!==M) throw Error("Invalid dimensions");
  const w=Float64Array.from({length:SIZE},(_,i)=>bytes.readInt16LE(i*2)/8192);
  const table=unpackRows(data.counts);
  return {w,table,unit:feature(data.pairs)};
}
function predict(model,context,networkOnly=false) {
  const ctx=context.slice(-K);
  const p=neural(model.w,encode(ctx.padStart(K)),K,model.unit(ctx));
  if (networkOnly) return p;
  const q=new Float64Array(N).fill(1/N);
  for (let n=1;n<=Math.min(ORDER,ctx.length);n++) {
    const row=model.table.get(ctx.slice(-n));
    if (!row) break;
    const prior=1+row.length*.5;
    let total=prior;
    for (let k=0;k<N;k++) q[k]*=prior;
    for (let j=0;j<row.length;j+=2) {
      total+=row[j+1];
      q[row[j]]+=row[j+1];
    }
    for (let k=0;k<N;k++) q[k]/=total;
  }
  for (let k=0;k<N;k++) p[k]=.25*p[k]+.75*q[k];
  return p;
}
function generate(model,prompt,count=100,rng=Math.random) {
  let ctx=normalize(prompt), out="";
  for (let i=0;i<count;i++) {
    const p=predict(model,ctx);
    let r=rng(),k=0;
    while (k<N-1 && (r-=p[k])>0) k++;
    out+=alphabet[k];
    ctx=ctx.slice(1-K)+alphabet[k];
  }
  return out;
}
if (require.main===module) {
  if (process.argv[2]==="--train") console.log(JSON.stringify(train(load().train)));
  else console.log(generate(unpack(require("./academy-148.json")),process.argv[2]??"historien om ",240,random(148)));
}
module.exports={random,learn,feature,train,unpack,predict,generate,K,SIZE};

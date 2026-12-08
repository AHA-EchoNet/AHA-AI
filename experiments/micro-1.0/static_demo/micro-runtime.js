/* Minimal CPU forward pass for the AHA Micro small Transformer. No external runtime. */
(function(root){
"use strict";
const BOS=257,EOS=258,PAD=256;
function create(bundle){
  if(bundle.format!=="aha-browser-micro-v1"||bundle.mode!=="demo")throw Error("Unsupported model");
  const {vocab,block,width:d,heads,layers}=bundle.config;
  if(d!==64||heads!==4||layers!==2||block!==64||vocab<259||vocab>512)throw Error("Unsupported config");
  const weights=bundle.weights;
  const w=(name,size)=>{
    const a=weights[name];
    if(!Array.isArray(a)||a.length!==size||a.some(x=>!Number.isFinite(x)))throw Error("Invalid weight "+name);
    return Float64Array.from(a);
  };
  const token=w("token.weight",vocab*d),position=w("position.weight",block*d);
  const norm=[w("norm.weight",d),w("norm.bias",d)];
  const stack=[];
  for(let i=0;i<layers;i++){
    const p="stack.layers."+i+".";
    stack.push({
      n1:[w(p+"norm1.weight",d),w(p+"norm1.bias",d)],
      n2:[w(p+"norm2.weight",d),w(p+"norm2.bias",d)],
      qkv:[w(p+"self_attn.in_proj_weight",3*d*d),w(p+"self_attn.in_proj_bias",3*d)],
      proj:[w(p+"self_attn.out_proj.weight",d*d),w(p+"self_attn.out_proj.bias",d)],
      ff1:[w(p+"linear1.weight",4*d*d),w(p+"linear1.bias",4*d)],
      ff2:[w(p+"linear2.weight",4*d*d),w(p+"linear2.bias",d)]
    });
  }
  const merges=bundle.merges, bytes=Array.from({length:256},(_,i)=>[i]);
  bytes.length=259;
  for(const pair of merges){
    if(!Array.isArray(pair)||pair.length!==2||!bytes[pair[0]]||!bytes[pair[1]])throw Error("Invalid merge");
    bytes.push([...bytes[pair[0]],...bytes[pair[1]]]);
  }
  if(bytes.length!==vocab)throw Error("Vocabulary mismatch");
  function encode(text){
    let ids=Array.from(new TextEncoder().encode(text));
    merges.forEach(([a,b],j)=>{
      const next=[];
      for(let i=0;i<ids.length;i++){
        if(ids[i]===a&&ids[i+1]===b){next.push(259+j);i++;}
        else next.push(ids[i]);
      }
      ids=next;
    });
    return ids;
  }
  function linear(x,m,b,n){
    const result=new Float64Array(n);
    for(let i=0;i<n;i++){
      let v=b?b[i]:0,off=i*x.length;
      for(let j=0;j<x.length;j++)v+=m[off+j]*x[j];
      result[i]=v;
    }
    return result;
  }
  function ln(x,[gain,bias]){
    let mean=0,variance=0;
    for(const v of x)mean+=v;
    mean/=x.length;
    for(const v of x)variance+=(v-mean)**2;
    const scale=1/Math.sqrt(variance/x.length+1e-5);
    return x.map((v,i)=>(v-mean)*scale*gain[i]+bias[i]);
  }
  function erf(x){
    const s=x<0?-1:1,z=Math.abs(x),t=1/(1+0.3275911*z);
    return s*(1-(((((1.061405429*t-1.453152027)*t)+1.421413741)*t-0.284496736)*t+0.254829592)*t*Math.exp(-z*z));
  }
  function gelu(x){return 0.5*x*(1+erf(x/Math.SQRT2));}
  function logits(ids){
    if(!ids.length||ids.length>block||ids.some(i=>!Number.isInteger(i)||i<0||i>=vocab))throw Error("Invalid tokens");
    let h=ids.map((id,p)=>Float64Array.from({length:d},(_,j)=>token[id*d+j]+position[p*d+j]));
    const hd=d/heads,scale=1/Math.sqrt(hd);
    for(const layer of stack){
      const qkv=h.map(x=>linear(ln(x,layer.n1),...layer.qkv,3*d));
      h=h.map((x,i)=>{
        const att=new Float64Array(d);
        for(let head=0;head<heads;head++){
          const off=head*hd,scores=new Float64Array(i+1);
          let max=-Infinity;
          for(let j=0;j<=i;j++){
            let s=0;
            for(let k=0;k<hd;k++)s+=qkv[i][off+k]*qkv[j][d+off+k];
            scores[j]=s*scale;max=Math.max(max,scores[j]);
          }
          let sum=0;
          for(let j=0;j<=i;j++){scores[j]=Math.exp(scores[j]-max);sum+=scores[j];}
          for(let j=0;j<=i;j++)for(let k=0;k<hd;k++)
            att[off+k]+=scores[j]/sum*qkv[j][2*d+off+k];
        }
        const projected=linear(att,...layer.proj,d);
        const res=x.map((v,j)=>v+projected[j]);
        const ff=linear(ln(res,layer.n2),...layer.ff1,4*d).map(gelu);
        const out=linear(ff,...layer.ff2,d);
        return res.map((v,j)=>v+out[j]);
      });
    }
    return linear(ln(h[h.length-1],norm),token,null,vocab);
  }
  function generate(prompt,count=16){
    if(typeof prompt!=="string"||!prompt.trim()||prompt.length>2000||!Number.isInteger(count)||count<1||count>32)throw Error("Invalid prompt or count");
    const ids=[BOS,...encode(prompt)],out=[];
    let stop="length";
    for(let i=0;i<count;i++){
      const values=logits(ids.slice(-block));
      let best=-1,score=-Infinity;
      for(let j=0;j<values.length;j++){
        if(j!==PAD&&j!==BOS&&values[j]>score){best=j;score=values[j];}
      }
      if(best<0)throw Error("Invalid logits");
      if(best===EOS){stop="eos";break;}
      ids.push(best);out.push(best);
    }
    const raw=Uint8Array.from(out.flatMap(i=>bytes[i]));
    let text,valid_utf8=true;
    try{text=new TextDecoder("utf-8",{fatal:true}).decode(raw);}
    catch{text=new TextDecoder().decode(raw);valid_utf8=false;}
    return {text,ids:out,valid_utf8,stop};
  }
  return {encode,logits,generate};
}
if(typeof module!=="undefined"&&module.exports)module.exports={create};
else root.AHA_MICRO_CREATE=create;
})(globalThis);

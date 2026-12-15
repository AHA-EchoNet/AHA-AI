// Same decoder as transformer.py, with one key/value cache per question.
function unpack(data) {
  const weights = {};
  for (let [key,[scale,encoded]] of Object.entries(data)) {
    const raw=atob(encoded), array=new Float32Array(raw.length);
    for(let i=0;i<raw.length;i++) array[i]=(raw.charCodeAt(i)-128)*scale;
    weights[key]=array;
  }
  return weights;
}
function dot(x,w) {
  const n=w.length/x.length, y=new Float32Array(n);
  for(let i=0;i<x.length;i++){
    const a=x[i], off=i*n;
    for(let j=0;j<n;j++) y[j]+=a*w[off+j];
  }
  return y;
}
function norm(x){
  let v=0;
  for(let a of x) v+=a*a;
  const r=1/Math.sqrt(v/x.length+1e-5);
  return x.map(a=>a*r);
}
function attend(qkv,history){
  history.push(qkv);
  const n=history.length, y=new Float32Array(160);
  for(let h=0;h<160;h+=40){
    let a=new Float64Array(n), sum=0;
    for(let t=0;t<n;t++){
      for(let i=h;i<h+40;i++) a[t]+=qkv[i]*history[t][160+i];
      a[t]/=Math.sqrt(40);
    }
    let top=Math.max(...a);
    for(let t=0;t<n;t++) sum+=a[t]=Math.exp(a[t]-top);
    for(let t=0;t<n;t++) for(let i=h;i<h+40;i++)
      y[i]+=a[t]/sum*history[t][320+i];
  }
  return y;
}
function decode(source,question){
  const split=s=>s.toLowerCase().match(/[\p{L}\p{N}_]+|[^\p{L}\p{N}_\s]/gu)||[];
  const q=split(question),target=q.filter(w=>names.includes(w)).at(-1),facts=split(source).flatMap(w=>focusNames&&w===target?["<kilde>",w]:[w]);
  const words=["<start>","<kilde>",...facts,"<spørsmål>",...q,"<svar>"];
  const ids=words.map(w=>vocab.indexOf(w)), cache=[[],[],[],[]], output=[];
  if(ids.includes(-1)) throw Error('Ukjent ord i denne versjonen: '+words[ids.indexOf(-1)]);
  if(ids.length>55) throw Error('Prøv et kortere spørsmål.');
  for(let t=0;t<ids.length;t++){
    const start=160*ids[t], x=W.word.slice(start,start+160);
    for(let i=0;i<160;i++) x[i]+=W.pos[160*t+i];
    for(let j=0;j<4;j++){
      let z=dot(attend(dot(norm(x),W['q'+j]),cache[j]),W['o'+j]);
      for(let i=0;i<160;i++) x[i]+=z[i];
      z=dot(norm(x),W['u'+j]);
      for(let i=0;i<z.length;i++) if(z[i]<0)z[i]=0;
      z=dot(z,W['v'+j]);
      for(let i=0;i<160;i++) x[i]+=z[i];
    }
    if(t===ids.length-1){
      const scores=dot(norm(x),W.out), id=scores.indexOf(Math.max(...scores));
      if(id===5)return output;
      if(output.length===8||id<6) break;
      output.push(vocab[id]);
      ids.push(id);
    }
  }
  throw Error('Modellen avsluttet ikke svaret. Prøv en annen formulering.');
}

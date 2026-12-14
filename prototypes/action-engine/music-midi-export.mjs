// Format 1 SMF; synth/effects are not encoded as audio.
export function exportMusicMidi(studio,state){
 studio.actions['music:studio'](state,{type:'tempo',bpm:state.bpm});
 const ppq=480,barTicks=1920,bars=state.bars??1,end=bars*barTicks;
 const be=(n,count)=>Array.from({length:count},(_,i)=>(n>>>((count-i-1)*8))&255);
 const vlq=n=>{if(!Number.isInteger(n)||n<0||n>0xfffffff)throw Error('invalid MIDI delta');const b=[n&127];while((n>>>=7)>0)b.unshift((n&127)|128);return b;};
 const ascii=s=>Array.from(s,c=>c.charCodeAt(0));
 const chunk=(name,data)=>[...ascii(name),...be(data.length,4),...data];
 const event=(time,order,bytes)=>({time,order,bytes});
 const tick=step=>Math.round(step*120+(step%2?120*state.swing/100:0));
 const encode=events=>{
  events.sort((a,b)=>a.time-b.time||a.order-b.order);
  let last=0;const out=[];
  for(const e of events){out.push(...vlq(e.time-last),...e.bytes);last=e.time;}
  out.push(...vlq(Math.max(0,end-last)),255,47,0);
  return chunk('MTrk',out);
 };
 const tempo=Math.round(60000000/state.bpm);
 const tracks=[encode([event(0,0,[255,81,3,...be(tempo,3)]),event(0,1,[255,88,4,4,2,24,8])])];
 const drums={kick:36,snare:38,hat:42,perc:39},programs={bass:38,pad:89,lead:81,keys:4};
 let channel=0;
 for(const t of (typeof studio.audibleTracks==='function'?studio.audibleTracks(state):state.tracks)){
  if(t.muted||t.gainDb<=-60)continue;
  const drum=Object.hasOwn(drums,t.instrument);
  if(!drum&&!Object.hasOwn(programs,t.instrument))continue;
  let ch=9;if(!drum){if(channel===9)channel++;if(channel>=16)throw Error('too many melodic MIDI channels');ch=channel++;}
  // Drum tracks share MIDI channel 10; avoid channel-wide volume/pan conflicts.
  const events=[];
  if(!drum){events.push(event(0,0,[192+ch,programs[t.instrument]]),event(0,1,[176+ch,7,Math.max(1,Math.min(127,Math.round(127*10**(t.gainDb/20))))]),event(0,2,[176+ch,10,Math.round((t.pan+100)*127/200)]));}
  const note=(pitch,start,stop,velocity)=>{events.push(event(start,4,[144+ch,pitch,velocity]),event(stop,3,[128+ch,pitch,0]));};
  if(drum){
   const velocity=Math.max(1,Math.min(127,Math.round(110*10**(t.gainDb/40))));
   for(let b=1;b<=bars;b++)studio.stepsFor(t,b).forEach((v,i)=>{if(v){const at=tick((b-1)*16+i);note(drums[t.instrument],at,Math.min(end,at+Math.min(45,tick((b-1)*16+i+1)-at)),velocity);}});
  }else{
   // Merge overlapping same-pitch spans to prevent premature note-offs.
   const byPitch=new Map();
   for(const n of t.notes??[]){const list=byPitch.get(n.pitch)??[];list.push({start:tick(n.step),end:tick(n.step+n.length),velocity:Math.max(1,Math.min(127,Math.round(n.velocity*127)))});byPitch.set(n.pitch,list);}
   for(const [pitch,list] of byPitch){list.sort((a,b)=>a.start-b.start);const merged=[];for(const n of list){const prev=merged.at(-1);if(prev&&n.start<prev.end)prev.end=Math.max(prev.end,n.end);else merged.push({...n});}for(const n of merged)note(pitch,n.start,n.end,n.velocity);}
  }
  tracks.push(encode(events));
 }
 return Uint8Array.from([...chunk('MThd',[0,1,...be(tracks.length,2),...be(ppq,2)]),...tracks.flat()]);
}

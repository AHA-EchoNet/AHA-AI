// RC29: render sequentially from a frozen snapshot; no external archive dependency.
export function createStemPackage({studio,createRenderPlan,render,serialize,makeArchive,limitBytes=128*1024*1024}){
 if(typeof render!=='function'||typeof serialize!=='function'||typeof makeArchive!=='function'||typeof createRenderPlan!=='function')throw Error('missing export dependencies');
 function plan(state,sampleRate=44100){
  const p=createRenderPlan(studio,state,{sampleRate,longExport:true}),sources=[{name:'mix.wav',type:'mix'},...p.tracks.map((t,i)=>({name:`stem-${String(i+1).padStart(2,'0')}-${t.id.replace(/[^a-zA-Z0-9_-]/g,'_')}.wav`,type:'track',trackId:t.id}))];
  if(typeof studio.transitionsAt==='function'&&Array.from({length:state.bars??1},(_,i)=>studio.transitionsAt(state,i*16).length).some(Boolean))sources.push({name:'stem-fx.wav',type:'fx'});
  const project=serialize(state),estimatedBytes=sources.length*(44+p.frames*4)+project.length*3+65536;
  return {sources,sampleRate,frames:p.frames,duration:p.duration,estimatedBytes,allowed:estimatedBytes<=limitBytes,limitBytes};
 }
 async function build(state,{sampleRate=44100,isCancelled=()=>false,onProgress=()=>{}}={}){
  const snapshot=JSON.parse(JSON.stringify(state)),p=plan(snapshot,sampleRate);
  if(!p.allowed)throw Error('Samlet eksport overskrider minnebudsjettet. Eksporter enkeltspor eller bruk kortere arrangement.');
  const files=[],entries=[];let bytes=0;
  for(const source of p.sources){
   if(isCancelled())return {status:'cancelled'};
   const r=await render(snapshot,{sampleRate,longExport:true,trackId:source.trackId,fxOnly:source.type==='fx'});
   if(isCancelled())return {status:'cancelled'};
   if(!(r.bytes instanceof Uint8Array)||r.bytes.length!==44+p.frames*4)throw Error('unexpected WAV length');
   bytes+=r.bytes.length;if(bytes>limitBytes)throw Error('package size limit');
   files.push({name:source.name,bytes:r.bytes});entries.push({...source,bytes:r.bytes.length,clippedSamples:r.clippedSamples??0});onProgress(entries.length,p.sources.length,source.name);
  }
  const manifest={schema:'aha-studios-stems',version:1,sampleRate:p.sampleRate,channels:2,bitsPerSample:16,frames:p.frames,duration:p.duration,bars:snapshot.bars??1,bpm:snapshot.bpm,files:entries,notes:'Processed audible tracks and transition bus share time origin and master gain. PCM clipping/rounding may prevent exact reconstruction. Muted and non-solo tracks are omitted.'};
  const encoder=new TextEncoder();
  files.push({name:'project.json',bytes:encoder.encode(serialize(snapshot))},{name:'manifest.json',bytes:encoder.encode(JSON.stringify(manifest,null,2))});
  if(isCancelled())return {status:'cancelled'};
  return {status:'ready',archive:makeArchive(files,{limitBytes}),manifest};
 }
 return {plan,build};
}
export function createStoredZip(files,{limitBytes=128*1024*1024}={}){
 if(!Array.isArray(files)||!files.length||files.length>32)throw Error('invalid zip files');
 const table=Uint32Array.from({length:256},(_,i)=>{let c=i;for(let k=0;k<8;k++)c=c&1?0xedb88320^(c>>>1):c>>>1;return c>>>0;});
 const crc=bytes=>{let c=0xffffffff;for(const b of bytes)c=table[(c^b)&255]^(c>>>8);return (c^0xffffffff)>>>0;};
 const enc=new TextEncoder(),names=new Set(),local=[],central=[];let offset=0,centralSize=0;
 for(const file of files){
  if(typeof file.name!=='string'||!/^[a-zA-Z0-9_.-]{1,100}$/.test(file.name)||file.name==='.'||file.name==='..'||names.has(file.name)||!(file.bytes instanceof Uint8Array))throw Error('invalid zip entry');
  names.add(file.name);const name=enc.encode(file.name),data=file.bytes,size=data.length,checksum=crc(data);
  const h=new Uint8Array(30+name.length),v=new DataView(h.buffer);v.setUint32(0,0x04034b50,true);v.setUint16(4,20,true);v.setUint16(12,33,true);v.setUint32(14,checksum,true);v.setUint32(18,size,true);v.setUint32(22,size,true);v.setUint16(26,name.length,true);h.set(name,30);
  const c=new Uint8Array(46+name.length),w=new DataView(c.buffer);w.setUint32(0,0x02014b50,true);w.setUint16(4,20,true);w.setUint16(6,20,true);w.setUint16(14,33,true);w.setUint32(16,checksum,true);w.setUint32(20,size,true);w.setUint32(24,size,true);w.setUint16(28,name.length,true);w.setUint32(42,offset,true);c.set(name,46);
  local.push(h,data);central.push(c);offset+=h.length+size;centralSize+=c.length;
  if(offset+centralSize+22>limitBytes)throw Error('zip size limit');
 }
 const end=new Uint8Array(22),e=new DataView(end.buffer);e.setUint32(0,0x06054b50,true);e.setUint16(8,files.length,true);e.setUint16(10,files.length,true);e.setUint32(12,centralSize,true);e.setUint32(16,offset,true);
 return {parts:[...local,...central,end],size:offset+centralSize+22};
}

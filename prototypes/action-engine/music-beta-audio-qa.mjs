// RC31: inspect exported PCM, never infer subjective quality.
export function inspectBetaWav(bytes,{bars,bpm}){
 if(!(bytes instanceof Uint8Array)||bytes.length<44||!Number.isInteger(bars)||bars<1||bars>64||!Number.isFinite(bpm)||bpm<40||bpm>240)throw Error('invalid beta WAV input');
 const d=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),str=(o,n)=>String.fromCharCode(...bytes.subarray(o,o+n));
 if(str(0,4)!=='RIFF'||str(8,4)!=='WAVE'||str(12,4)!=='fmt '||str(36,4)!=='data'||d.getUint32(4,true)!==bytes.length-8||d.getUint32(16,true)!==16||d.getUint16(20,true)!==1||d.getUint16(22,true)!==2||d.getUint16(34,true)!==16||d.getUint32(40,true)!==bytes.length-44||(bytes.length-44)%4)throw Error('invalid PCM WAV');
 const rate=d.getUint32(24,true),frames=(bytes.length-44)/4;
 if(![44100,48000].includes(rate)||d.getUint32(28,true)!==rate*4||d.getUint16(32,true)!==4||frames>19000000)throw Error('invalid WAV format');
 const arrangementFrames=Math.round(bars*240/bpm*rate);
 if(arrangementFrames>frames||Math.abs(frames-arrangementFrames-4*rate)>2)throw Error('unexpected WAV duration');
 let peak=0,sum=0,arrSum=0,saturated=0,nonzero=0,left=0,right=0,cross=0;
 const sections=Array.from({length:bars},()=>({sum:0,count:0}));
 for(let i=0;i<frames;i++){
  const l=d.getInt16(44+i*4,true)/32768,r=d.getInt16(46+i*4,true)/32768,p=Math.max(Math.abs(l),Math.abs(r)),power=l*l+r*r;
  peak=Math.max(peak,p);sum+=power;saturated+=Number(l===-1||l===32767/32768)+Number(r===-1||r===32767/32768);if(p>0)nonzero++;
  if(i<arrangementFrames){arrSum+=power;left+=l*l;right+=r*r;cross+=l*r;const b=sections[Math.min(bars-1,Math.floor(i*bars/arrangementFrames))];b.sum+=power;b.count+=2;}
 }
 const db=x=>x>0?20*Math.log10(x):null,round=x=>x===null?null:Math.round(x*100)/100;
 return {sampleRate:rate,frames,durationSeconds:round(frames/rate),arrangementSeconds:round(arrangementFrames/rate),peakDbfs:round(db(peak)),rmsDbfs:round(db(Math.sqrt(arrSum/(arrangementFrames*2)))),wholeFileRmsDbfs:round(db(Math.sqrt(sum/(frames*2)))),saturatedSamples:saturated,nonzeroFrames:nonzero,stereoCorrelation:left&&right?round(cross/Math.sqrt(left*right)):null,barRmsDbfs:sections.map(b=>round(db(Math.sqrt(b.sum/b.count)))),limitation:'PCM sample statistics, not true peak, LUFS or subjective quality.'};
}

// Bounded offline analysis of pre-PCM float samples.
export function analyzeMusicAudio(buffer,{arrangementSeconds=buffer.length/buffer.sampleRate,bars=1}={}){
 const channels=buffer.numberOfChannels,rate=buffer.sampleRate,frames=buffer.length;
 if(![1,2].includes(channels)||!Number.isInteger(rate)||rate<16000||rate>192000||!Number.isInteger(frames)||frames<1||frames>6000000||!Number.isFinite(arrangementSeconds)||arrangementSeconds<=0||arrangementSeconds>frames/rate+1/rate||!Number.isInteger(bars)||bars<1||bars>16)throw Error('invalid audio analysis input');
 const data=Array.from({length:channels},(_,i)=>buffer.getChannelData(i));
 if(data.some(x=>x.length!==frames))throw Error('invalid channel length');
 const end=Math.min(frames,Math.max(1,Math.round(arrangementSeconds*rate))),db=x=>x>0?20*Math.log10(x):null;
 const sum=Array(channels).fill(0),arr=Array(channels).fill(0),perBar=Array.from({length:bars},()=>({sum:0,count:0,peak:0}));
 let peak=0,arrPeak=0,clipped=0,cross=0,nearClip=0;
 for(let i=0;i<frames;i++){
  for(let c=0;c<channels;c++){
   const x=data[c][i];if(!Number.isFinite(x))throw Error('non-finite audio');
   const abs=Math.abs(x);peak=Math.max(peak,abs);sum[c]+=x*x;if(abs>=1)clipped++;if(abs>=.98)nearClip++;
   if(i<end){arr[c]+=x*x;arrPeak=Math.max(arrPeak,abs);const b=perBar[Math.min(bars-1,Math.floor(i*bars/end))];b.sum+=x*x;b.count++;b.peak=Math.max(b.peak,abs);}
  }
  if(channels===2&&i<end)cross+=data[0][i]*data[1][i];
 }
 const rms=Math.sqrt(arr.reduce((a,b)=>a+b,0)/(end*channels));
 const left=Math.sqrt(arr[0]/end),right=channels===2?Math.sqrt(arr[1]/end):null;
 const correlation=channels===2&&arr[0]>0&&arr[1]>0?Math.max(-1,Math.min(1,cross/Math.sqrt(arr[0]*arr[1]))):null;
 const balanceDb=channels===2&&left>0&&right>0?20*Math.log10(left/right):null;
 const bandEdges=[0,60,250,500,2000,6000,rate/2],bandEnergy=Array(6).fill(0);
 const size=4096,windows=Math.min(96,Math.max(1,Math.ceil(end/size))),window=Float64Array.from({length:size},(_,i)=>.5-.5*Math.cos(2*Math.PI*i/(size-1)));
 function fft(re,im){
  for(let i=1,j=0;i<size;i++){let bit=size>>1;for(;j&bit;bit>>=1)j^=bit;j^=bit;if(i<j)[re[i],re[j]]=[re[j],re[i]];}
  for(let len=2;len<=size;len*=2){const angle=-2*Math.PI/len,wr=Math.cos(angle),wi=Math.sin(angle);
   for(let i=0;i<size;i+=len){let ur=1,ui=0;for(let j=0;j<len/2;j++){const a=i+j,b=a+len/2,vr=re[b]*ur-im[b]*ui,vi=re[b]*ui+im[b]*ur;re[b]=re[a]-vr;im[b]=im[a]-vi;re[a]+=vr;im[a]+=vi;const nr=ur*wr-ui*wi;ui=ur*wi+ui*wr;ur=nr;}}
  }
 }
 for(let w=0;w<windows;w++){
  const offset=Math.round(Math.max(0,end-size)*(windows===1?0:w/(windows-1)));
  for(const channel of data){
   const n=Math.min(size,end-offset),re=new Float64Array(size),im=new Float64Array(size);let mean=0;
   for(let i=0;i<n;i++)mean+=channel[offset+i];mean/=n;
   for(let i=0;i<n;i++)re[i]=(channel[offset+i]-mean)*window[i];
   fft(re,im);
   for(let k=1;k<=size/2;k++){const hz=k*rate/size;let b=bandEdges.findIndex((v,i)=>i>0&&(hz<v||i===bandEdges.length-1))-1;if(b>=0)bandEnergy[b]+=(re[k]**2+im[k]**2)*(k===size/2?1:2);}
  }
 }
 const total=bandEnergy.reduce((a,b)=>a+b,0),warnings=[];
 if(peak===0)warnings.push({code:'silence',text:'Ingen signalenergi i den gjengitte lydfilen. Kontroller mute, solo og noter.'});
 else if(clipped)warnings.push({code:'clipping',text:'Samples når eller overskrider full skala før PCM-konvertering. Reduser nivå og mål på nytt.'});
 else if(peak>=.98)warnings.push({code:'headroom',text:'Sample-toppen er nær full skala. Vurder mer nivåmargin.'});
 if(channels===2&&((left===0&&right>0)||(right===0&&left>0)||balanceDb!==null&&Math.abs(balanceDb)>6))warnings.push({code:'balance',text:'Kanalene har ulik RMS-energi. Kontroller panorering og stereobalanse dersom dette ikke er tilsiktet.'});
 if(correlation!==null&&correlation<-.2)warnings.push({code:'phase',text:'Negativ stereokorrelasjon. Kontroller hvordan miksen fungerer i mono.'});
 return {basis:'rendered-float-audio',sampleRate:rate,channels,frames,arrangementFrames:end,peakDbfs:db(peak),rmsDbfs:db(rms),crestDb:rms>0?db(arrPeak/rms):null,clippedSamples:clipped,nearClipSamples:nearClip,headroomDb:peak>0?-db(peak):null,stereo:{leftRmsDbfs:db(left),rightRmsDbfs:right===null?null:db(right),balanceDb,correlation},bands:bandEnergy.map((e,i)=>({fromHz:bandEdges[i],toHz:bandEdges[i+1],percent:total>0?100*e/total:0})),bars:perBar.map((b,i)=>({bar:i+1,rmsDbfs:b.count?db(Math.sqrt(b.sum/b.count)):null,peakDbfs:db(b.peak)})),windows,warnings,limitation:'Sample-peak og RMS, ikke true peak eller LUFS. RMS og stereo gjelder arrangementet; toppnivå inkluderer etterklang. FFT-bånd er et utvalg av tidsvinduer, ikke en fasit for ønsket klang.'};
}

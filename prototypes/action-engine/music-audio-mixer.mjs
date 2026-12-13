// Web Audio track bus; effect parameters are validated by RC3 studio.
export function createTrackBus(audio,track,effects,destination=audio.destination,{meter=false,live=false,audible=true}={}){
 const nodes=[];
 const node=(n)=>{nodes.push(n);return n;};
 const input=node(audio.createGain());
 const low=node(audio.createBiquadFilter()),mid=node(audio.createBiquadFilter()),high=node(audio.createBiquadFilter());
 low.type='lowshelf';low.frequency.value=180;low.gain.value=effects.lowDb;
 mid.type='peaking';mid.frequency.value=1000;mid.Q.value=1;mid.gain.value=effects.midDb;
 high.type='highshelf';high.frequency.value=4500;high.gain.value=effects.highDb;
 const compressor=node(audio.createDynamicsCompressor());compressor.threshold.value=effects.thresholdDb;compressor.ratio.value=effects.ratio;compressor.knee.value=12;compressor.attack.value=.008;compressor.release.value=.18;
 const pan=node(audio.createStereoPanner());pan.pan.value=track.pan/100;
 input.connect(low);low.connect(mid);mid.connect(high);high.connect(compressor);compressor.connect(pan);
 const dry=node(audio.createGain()),output=node(audio.createGain());
 const wetR=effects.reverb/100,wetD=effects.delay/100;
 dry.gain.value=(1-wetR)*(1-wetD);pan.connect(dry);dry.connect(output);
 if(wetR>0){
  const reverb=node(audio.createConvolver()),wet=node(audio.createGain());
  const length=Math.max(1,Math.floor(audio.sampleRate*1.2)),buffer=audio.createBuffer(2,length,audio.sampleRate);
  let seed=12345;
  for(let c=0;c<2;c++){const data=buffer.getChannelData(c);for(let i=0;i<length;i++){seed=(Math.imul(seed,1664525)+1013904223)>>>0;data[i]=(seed/4294967296*2-1)*Math.pow(1-i/length,3);}}
  reverb.buffer=buffer;wet.gain.value=wetR*(1-wetD);pan.connect(reverb);reverb.connect(wet);wet.connect(output);
 }
 if(wetD>0){
  const delay=node(audio.createDelay(1)),wet=node(audio.createGain());
  delay.delayTime.value=effects.delayMs/1000;wet.gain.value=wetD;pan.connect(delay);delay.connect(wet);wet.connect(output);
 }
 output.gain.value=1;
 const gate=live?node(audio.createGain()):output;
 if(live){input.gain.value=10**(track.gainDb/20);gate.gain.value=audible?1:0;output.connect(gate);}
 gate.connect(destination);
 function updateMix(next,fx,isAudible,time){
  if(!live)throw Error('not a live track bus');
  if(!Number.isFinite(time)||time<0)throw Error('invalid update time');
  const smooth=(param,value)=>{param.cancelScheduledValues(time);param.setTargetAtTime(value,time,.012);};
  smooth(input.gain,10**(next.gainDb/20));smooth(gate.gain,isAudible?1:0);
  smooth(low.gain,fx.lowDb);smooth(mid.gain,fx.midDb);smooth(high.gain,fx.highDb);
  if(!(next.automation?.pan?.length))smooth(pan.pan,next.pan/100);
 }
 const analyser=meter&&typeof audio.createAnalyser==='function'?node(audio.createAnalyser()):null;
 let meterSamples=null;if(analyser){analyser.fftSize=512;gate.connect(analyser);meterSamples=new Float32Array(analyser.fftSize);}
 function level(){if(!analyser)return 0;analyser.getFloatTimeDomainData(meterSamples);let peak=0;for(const x of meterSamples)peak=Math.max(peak,Math.abs(x));return peak;}
 function automate({gainStart,gainEnd,panStart,panEnd,time,duration}){
  if(![gainStart,gainEnd,panStart,panEnd,time,duration].every(Number.isFinite)||time<0||duration<=0||gainStart>0||gainEnd>0||gainStart< -60||gainEnd< -60||Math.abs(panStart)>100||Math.abs(panEnd)>100)throw Error('invalid automation interval');
  output.gain.setValueAtTime(10**(gainStart/20),time);output.gain.linearRampToValueAtTime(10**(gainEnd/20),time+duration);
  pan.pan.setValueAtTime(panStart/100,time);pan.pan.linearRampToValueAtTime(panEnd/100,time+duration);
 }
 return {input,automate,level,updateMix,dispose(){for(const n of nodes)try{n.disconnect();}catch{}}};
}

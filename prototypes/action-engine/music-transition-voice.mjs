// Original synthesized transition effects.
export function createTransitionVoice(audio,event,time,destination){
 if(!['riser','sweep','impact'].includes(event?.kind)||!Number.isFinite(event.duration)||event.duration<=0||event.duration>6||!Number.isFinite(event.gainDb)||event.gainDb< -48||event.gainDb> -6||!Number.isFinite(time)||time<0)throw Error('invalid transition voice');
 const duration=event.duration,gain=audio.createGain(),level=.25*10**(event.gainDb/20),source=audio.createBufferSource(),filter=audio.createBiquadFilter();
 const length=Math.max(1,Math.ceil(audio.sampleRate*duration)),buffer=audio.createBuffer(1,length,audio.sampleRate),samples=buffer.getChannelData(0);
 let seed=(15433+event.bar*1237+event.kind.charCodeAt(0)*83)>>>0;
 for(let i=0;i<length;i++){seed=(Math.imul(seed,1664525)+1013904223)>>>0;const p=i/length,noise=seed/4294967296*2-1;samples[i]=event.kind==='impact'?.7*noise+.3*Math.sin(2*Math.PI*(55*i/audio.sampleRate+3*p)*(1-.25*p)):noise;}
 source.buffer=buffer;filter.type=event.kind==='impact'?'lowpass':'bandpass';filter.Q.value=event.kind==='impact'?.707:1.2;
 const start=event.kind==='riser'?180:event.kind==='sweep'?8500:1800,end=event.kind==='riser'?8500:event.kind==='sweep'?180:100;
 filter.frequency.setValueAtTime(start,time);filter.frequency.exponentialRampToValueAtTime(end,time+duration);
 const g=gain.gain,fade=Math.min(.015,duration/4);
 g.setValueAtTime(0,time);
 if(event.kind==='riser'){g.linearRampToValueAtTime(level,time+duration-fade);g.linearRampToValueAtTime(0,time+duration);}
 else{g.linearRampToValueAtTime(level,time+fade);g.linearRampToValueAtTime(0,time+duration);}
 source.connect(filter);filter.connect(gain);gain.connect(destination);
 return {source,nodes:[source,filter,gain],start(){source.start(time);source.stop(time+duration);}};
}

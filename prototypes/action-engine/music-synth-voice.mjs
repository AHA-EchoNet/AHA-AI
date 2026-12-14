// Voice synthesis; tested with simulated Web Audio nodes.
export function createSynthVoice(audio,patch,n,{time,duration,volume,destination}){
 const osc=audio.createOscillator(),filter=audio.createBiquadFilter(),gain=audio.createGain();
 const nodes=[osc,filter,gain];
 const frequency=440*Math.pow(2,(n.pitch-69)/12);
 const maxHz=Math.min(12000,audio.sampleRate*.45);
 osc.type=patch.wave;osc.frequency.setValueAtTime(frequency,time);
 filter.type='lowpass';filter.frequency.setValueAtTime(Math.min(maxHz,patch.cutoff),time);filter.Q.value=patch.resonance;
 const attack=Math.min(duration,patch.attack/1000),decay=Math.min(Math.max(0,duration-attack),patch.decay/1000),release=patch.release/1000;
 const peak=Math.max(0,volume),sustain=peak*patch.sustain/100;
 const sustainAtEnd=attack>=duration?peak:decay>0?sustain:sustain;
 gain.gain.setValueAtTime(0,time);
 if(attack>0)gain.gain.linearRampToValueAtTime(peak,time+attack);else gain.gain.setValueAtTime(peak,time);
 if(duration>attack){if(decay>0)gain.gain.linearRampToValueAtTime(sustain,time+attack+decay);else gain.gain.setValueAtTime(sustain,time+attack);}
 gain.gain.setValueAtTime(sustainAtEnd,time+duration);gain.gain.linearRampToValueAtTime(0,time+duration+release);
 osc.connect(filter);filter.connect(gain);gain.connect(destination);
 let lfo=null;
 if(patch.lfoDepth>0){
  lfo=audio.createOscillator();const amount=audio.createGain();nodes.push(lfo,amount);
  lfo.type='sine';lfo.frequency.setValueAtTime(patch.lfoRate,time);
  amount.gain.value=Math.max(0,Math.min(patch.lfoDepth,Math.min(maxHz,patch.cutoff)-20,maxHz-Math.min(maxHz,patch.cutoff)));
  lfo.connect(amount);amount.connect(filter.frequency);
 }
 return {source:osc,lfo,nodes,start(){if(lfo){lfo.start(time);lfo.stop(time+duration+release+.01);}osc.start(time);osc.stop(time+duration+release+.01);}};
}

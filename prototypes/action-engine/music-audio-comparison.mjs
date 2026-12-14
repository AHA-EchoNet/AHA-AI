// RC18 measured differences, not subjective quality scoring.
export function compareMusicAudio(before,after){
 const valid=a=>a?.basis==='rendered-float-audio'&&Number.isFinite(a.sampleRate)&&[1,2].includes(a.channels)&&Number.isInteger(a.frames)&&a.frames>0&&Number.isInteger(a.arrangementFrames)&&a.arrangementFrames>0&&a.arrangementFrames<=a.frames&&Number.isInteger(a.clippedSamples)&&a.clippedSamples>=0&&a.clippedSamples<=a.frames*a.channels&&Array.isArray(a.bands)&&a.bands.length===6&&Array.isArray(a.warnings)&&[a.peakDbfs,a.rmsDbfs,a.headroomDb,a.stereo?.balanceDb,a.stereo?.correlation].every(x=>x===null||Number.isFinite(x))&&a.bands.every(b=>Number.isFinite(b.fromHz)&&Number.isFinite(b.toHz)&&b.toHz>b.fromHz&&Number.isFinite(b.percent)&&b.percent>=0&&b.percent<=100.000001);
 if(!valid(before)||!valid(after)||before.sampleRate!==after.sampleRate||before.channels!==after.channels||before.bands.some((b,i)=>b.fromHz!==after.bands[i].fromHz||b.toHz!==after.bands[i].toHz))throw Error('incompatible analysis');
 const delta=(a,b)=>a===null||b===null?null:b-a;
 const sameDuration=before.arrangementFrames===after.arrangementFrames;
 const clipBefore=before.clippedSamples/(before.frames*before.channels),clipAfter=after.clippedSamples/(after.frames*after.channels);
 const warnings=[];
 if(after.peakDbfs===null&&before.peakDbfs!==null)warnings.push('Forslaget gir et stille signal.');
 if(clipAfter>clipBefore)warnings.push('Andelen samples ved eller over full skala øker.');
 if(after.warnings.some(w=>w.code==='phase')&&!before.warnings.some(w=>w.code==='phase'))warnings.push('Forslaget introduserer varsel om negativ stereokorrelasjon.');
 if(after.warnings.some(w=>w.code==='balance')&&!before.warnings.some(w=>w.code==='balance'))warnings.push('Forslaget introduserer varsel om ulik kanalenergi.');
 if(!sameDuration)warnings.push('Arrangementene har ulik lengde. RMS-verdiene gjelder ulike tidsperioder.');
 const metrics=[{id:'peak',label:'Sample peak',unit:'dBFS',before:before.peakDbfs,after:after.peakDbfs},{id:'rms',label:'RMS',unit:'dBFS',before:before.rmsDbfs,after:after.rmsDbfs},{id:'headroom',label:'Nivåmargin',unit:'dB',before:before.headroomDb,after:after.headroomDb},{id:'clipping',label:'Samples ved/over full skala',unit:'samples',before:before.clippedSamples,after:after.clippedSamples},{id:'balance',label:'Stereobalanse L/R',unit:'dB',before:before.stereo.balanceDb,after:after.stereo.balanceDb},{id:'correlation',label:'Stereokorrelasjon',unit:'',before:before.stereo.correlation,after:after.stereo.correlation}].map(m=>({...m,delta:delta(m.before,m.after)}));
 return {sameDuration,metrics,bands:before.bands.map((b,i)=>({fromHz:b.fromHz,toHz:b.toHz,before:b.percent,after:after.bands[i].percent,delta:after.bands[i].percent-b.percent})),warnings,limitation:'Målingene viser forskjeller, ikke en objektiv vurdering av musikalsk kvalitet. Lydprøvene er ikke nivånormalisert. Lytt før du velger.'};
}
export function suggestHeadroomReduction(analysis,masterDb=0){
 if(analysis?.basis!=='rendered-float-audio'||!Number.isFinite(masterDb)||masterDb>0||masterDb< -60)throw Error('invalid headroom input');
 if(analysis.peakDbfs===null)return {status:'no-signal'};
 if(!Number.isFinite(analysis.peakDbfs))throw Error('invalid peak');
 if(analysis.peakDbfs<=-3)return {status:'no-change'};
 const needed=Math.ceil((analysis.peakDbfs+3)*2)/2;
 const reduction=Math.min(needed,masterDb+60);
 if(reduction<=0)return {status:'limit'};
 return {status:'proposal',reductionDb:reduction,targetDb:masterDb-reduction,command:'Sett mastervolum til '+(masterDb-reduction)+' dB',predictedPeakDbfs:analysis.peakDbfs-reduction,limited:reduction<needed};
}

// RC19: measured overlap, not proof of perceptual masking.
export function createMixReview({studio,renderTrack}){
 if(typeof renderTrack!=='function'||typeof studio?.audibleTracks!=='function')throw Error('missing review dependencies');
 const aliases={kick:'basstrommen',snare:'skarptrommen',hat:'hi-haten',perc:'perkusjonen',bass:'bassen',pad:'paden',lead:'lead-synthen',keys:'pianoet'};
 const lowPriority=['pad','keys','lead'];
 const dbToPower=db=>db===null?0:10**(db/10);
 function review(state,reports){
  const tracks=studio.audibleTracks(state);
  if(tracks.length>8)throw Error('review supports at most eight audible tracks');
  const results=tracks.map(t=>{
   const a=reports.find(r=>r.id===t.id)?.analysis;
   if(!a||a.basis!=='rendered-float-audio'||!Array.isArray(a.bands)||a.bands.length!==6||!Array.isArray(a.bars)||a.bars.length!==(state.bars??1)||!(a.rmsDbfs===null||Number.isFinite(a.rmsDbfs))||a.bands.some(b=>!Number.isFinite(b.percent)||b.percent<0||b.percent>100.000001))throw Error('invalid track report');
   return {id:t.id,instrument:t.instrument,rmsDbfs:a.rmsDbfs,peakDbfs:a.peakDbfs,bands:a.bands.map(b=>b.percent),bars:a.bars.map(b=>b.rmsDbfs)};
  });
  const pairs=[];
  for(let i=0;i<results.length;i++)for(let j=i+1;j<results.length;j++){
   const a=results[i],b=results[j];if(a.rmsDbfs===null||b.rmsDbfs===null||Math.min(a.rmsDbfs,b.rmsDbfs)<-70)continue;
   const activeTogether=a.bars.filter((x,k)=>x!==null&&b.bars[k]!==null&&x>-65&&b.bars[k]>-65).length;
   if(!activeTogether)continue;
   const powersA=a.bands.map(x=>x/100*dbToPower(a.rmsDbfs)),powersB=b.bands.map(x=>x/100*dbToPower(b.rmsDbfs));
   const bands=powersA.map((x,k)=>({index:k,sharedPower:Math.min(x,powersB[k]),shareA:a.bands[k],shareB:b.bands[k],differenceDb:x>0&&powersB[k]>0?Math.abs(10*Math.log10(x/powersB[k])):null})).filter(x=>x.shareA>=12&&x.shareB>=12&&x.differenceDb!==null&&x.differenceDb<=12).sort((x,y)=>y.sharedPower-x.sharedPower);
   if(!bands.length)continue;
   const top=bands[0];let suggestion=null;
   if(top.index<=2){
    const candidate=[a,b].find(x=>lowPriority.includes(x.instrument));
    if(candidate){const t=state.tracks.find(t=>t.id===candidate.id),old=studio.effects(t).lowDb;
     if(old>-6&&state.tracks.filter(x=>x.instrument===candidate.instrument).length===1){const value=Math.max(-6,old-2);suggestion={trackId:t.id,command:`Sett basseQ på ${aliases[t.instrument]} til ${value} dB`,reason:`Prøv ${old} → ${value} dB bass-EQ på ${t.id}. Behold basstromme og bass som referanse.`};}
    }
   }
   pairs.push({a:a.id,b:b.id,bandIndex:top.index,bandOverlapPercent:Math.min(top.shareA,top.shareB),differenceDb:top.differenceDb,activeTogether,sharedPower:top.sharedPower,suggestion});
  }
  pairs.sort((a,b)=>b.sharedPower-a.sharedPower);
  return {tracks:results,pairs:pairs.slice(0,8),limitation:'Isolerte spor med effekter, automatisering og masterdemping. Samtidig aktivitet måles per takt, ikke per sample. Frekvensoverlapp kan være tilsiktet og er ikke bevis på maskering. Sammenlign og lytt før godkjenning.'};
 }
 async function analyze(state,{isCurrent=()=>true,onProgress=()=>{}}={}){
  const snapshot=JSON.parse(JSON.stringify(state)),tracks=studio.audibleTracks(snapshot);
  if(tracks.length>8)throw Error('review supports at most eight audible tracks');
  const reports=[];
  for(const t of tracks){
   if(!isCurrent())return {status:'stale'};
   const r=await renderTrack(snapshot,t.id);
   if(!isCurrent())return {status:'stale'};
   reports.push({id:t.id,analysis:r.analysis});onProgress(reports.length,tracks.length);
  }
  return {status:'review',...review(snapshot,reports)};
 }
 return {analyze,review};
}

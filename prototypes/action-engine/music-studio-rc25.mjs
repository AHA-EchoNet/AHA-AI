// RC25: preserve source, protect occupied melodic destinations.
export function createMusicStudioRC25(base){
 const clone=x=>JSON.parse(JSON.stringify(x)),drums=['kick','snare','hat','perc'];
 function action(state,args){
  if(args?.type!=='copy-section')return base.actions['music:studio'](state,args);
  base.actions['music:studio'](state,{type:'tempo',bpm:state.bpm});
  const {from,to,destination}=args,bars=state.bars??1,count=to-from+1,last=destination+count-1;
  if(![from,to,destination].every(Number.isInteger)||from<1||to<from||to>bars||destination<1||last>bars||!(last<from||destination>to))throw Error('Velg to adskilte, gyldige taktområder.');
  const srcStart=(from-1)*16,srcEnd=to*16,dstStart=(destination-1)*16,dstEnd=last*16,shift=dstStart-srcStart;
  const next=clone(state);let copiedNotes=0,copiedDrums=0;
  for(const t of next.tracks){
   const old=state.tracks.find(x=>x.id===t.id);
   if(drums.includes(t.instrument)){
    t.variations={...t.variations};
    for(let i=0;i<count;i++){t.variations[destination+i]=[...base.stepsFor(old,from+i)];copiedDrums++;}
   }else if(Array.isArray(t.notes)){
    if(t.notes.some(n=>n.step<dstEnd&&n.step+n.length>dstStart))throw Error('Målområdet inneholder allerede noter på '+t.id+'. Velg et tomt område.');
    const source=t.notes.filter(n=>n.step<srcEnd&&n.step+n.length>srcStart);
    if(source.some(n=>n.step<srcStart||n.step+n.length>srcEnd))throw Error('En note krysser kildeområdets grense på '+t.id+'.');
    t.notes=[...t.notes,...source.map(n=>({...n,step:n.step+shift}))].sort((a,b)=>a.step-b.step||a.pitch-b.pitch);copiedNotes+=source.length;
   }
  }
  next.sections=Array.from({length:bars},(_,i)=>state.sections?.[i]??'vers');
  for(let i=0;i<count;i++)next.sections[destination-1+i]=state.sections?.[from-1+i]??'vers';
  // Automation and transition events remain anchored at their original locations.
  const validated=base.deserialize(base.serialize(next));
  return {state:validated,explanation:`Kopierer takt ${from}–${to} til ${destination}–${last}: ${copiedNotes} noter og ${copiedDrums} trommespor-takter. Målområdets trommerytmer og seksjonsmarkører erstattes, men eksisterende melodinoter overskrives aldri. Automatisering og overgangseffekter kopieres ikke.`};
 }
 function propose({text,snapshot}){
  if(typeof text!=='string'||text.length>500||!Number.isSafeInteger(snapshot?.revision)||snapshot.revision<0)return {status:'clarify'};
  const normalized=text.normalize('NFC').toLowerCase().trim().replace(/\s+/g,' ').replace(/[.!]$/,'');
  const m=normalized.match(/^kopier takt (\d+)(?:-(\d+))? til takt (\d+)$/);
  if(!m)return base.propose({text,snapshot});
  try{const args={type:'copy-section',from:Number(m[1]),to:Number(m[2]??m[1]),destination:Number(m[3])},r=action(snapshot.state,args);return {status:'proposal',action:'studio',args,expectedRevision:snapshot.revision,explanation:r.explanation};}catch(e){return {status:'clarify',message:e.message};}
 }
 return {...base,actions:{'music:studio':action},propose};
}

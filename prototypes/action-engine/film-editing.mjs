// FilmWork PR 1103 editing contract. Host must supply verified timing metadata and actual validator. No rendering or live integration.
export function createEditingAssistant({validate,copy}){
 if(typeof validate!=='function'||typeof copy!=='function')throw Error('missing editing dependencies');
 function read(state){
  if(!Array.isArray(state?.clips)||!state.clips.length||state.clips.length>6||!Array.isArray(state.takes)||!Array.isArray(state.sources))throw Error('invalid timeline');
  if(state.timing?.status!=='verified-clear'||state.timing.recordedDialogue!==false||state.timing.externalAudio!==false||state.timing.absoluteCues!==false)throw Error('timing review required');
  const clips=validate(copy(state.clips),copy(state.takes));
  if(!Array.isArray(clips)||clips.length!==state.clips.length)throw Error('invalid validation result');
  for(let i=0;i<clips.length;i++){const c=clips[i],o=state.clips[i];if(!c||c.id!==o.id||c.source!==o.source||c.start!==o.start||c.end!==o.end)throw Error('validator changed timeline');}
  return clips;
 }
 function sourceInfo(state,id){
  const matches=state.sources.filter(s=>s.id===id);
  if(matches.length!==1)throw Error('unknown source');
  const s=matches[0];
  if(!Number.isFinite(s.duration)||s.duration<.5||s.dialogueStatus!=='verified'||!Array.isArray(s.dialogueIntervals))throw Error('source timing unknown');
  for(const i of s.dialogueIntervals)if(!Number.isFinite(i.start)||!Number.isFinite(i.end)||i.start<0||i.end<=i.start||i.end>s.duration)throw Error('invalid dialogue interval');
  return s;
 }
 const intersects=(a,b,i)=>Math.max(a,i.start)<Math.min(b,i.end);
 function edit(state,args){
  const clips=read(state),i=clips.findIndex(c=>c.id===args?.clipId);
  if(i<0)throw Error('unknown clip');
  const current=clips[i],s=sourceInfo(state,current.source);
  let next=copy(clips);
  if(args.operation==='trim'){
   if(!['start','end'].includes(args.edge)||!Number.isFinite(args.delta)||args.delta===0||!Number.isInteger(args.delta*2))throw Error('invalid trim');
   const boundary=current[args.edge]+args.delta;
   const c={...current,[args.edge]:boundary};
   if(c.start<0||c.end>s.duration||c.end-c.start<.5||!Number.isInteger(c.start*2)||!Number.isInteger(c.end*2))throw Error('trim outside source');
   if(s.dialogueIntervals.some(d=>intersects(Math.min(current[args.edge],boundary),Math.max(current[args.edge],boundary),d)))throw Error('dialogue review required');
   next[i]=c;
  }else if(args.operation==='move'){
   if(![-1,1].includes(args.delta)||i+args.delta<0||i+args.delta>=clips.length)throw Error('invalid move');
   const other=clips[i+args.delta],o=sourceInfo(state,other.source);
   if(s.dialogueIntervals.some(d=>intersects(current.start,current.end,d))||o.dialogueIntervals.some(d=>intersects(other.start,other.end,d)))throw Error('dialogue review required');
   [next[i],next[i+args.delta]]=[next[i+args.delta],next[i]];
  }else throw Error('unsupported editing operation');
  const checked=validate(copy(next),copy(state.takes));
  if(!Array.isArray(checked)||checked.length!==next.length||checked.some((c,j)=>['id','source','start','end'].some(k=>c[k]!==next[j][k])))throw Error('validator changed timeline');
  return next;
 }
 function preview({state,args,revision}){
  if(!Number.isSafeInteger(revision)||revision<0)return {status:'clarify',message:'Oppdater prosjektet først.'};
  try{const after=edit(state,args);return {status:'proposal',action:'editing-timeline',args:copy(args),expectedRevision:revision,before:copy(state.clips),after,durationBefore:state.clips.reduce((s,c)=>s+c.end-c.start,0),durationAfter:after.reduce((s,c)=>s+c.end-c.start,0),caveat:'Forhåndsvis klipperytme og kontinuitet. Ingen lyd- eller kildefiler endres.'};}
  catch(e){return {status:'clarify',message:e.message};}
 }
 function propose({state,clipId,text,revision}){
  if(typeof text!=='string'||text.length>250)return {status:'clarify'};
  const t=text.normalize('NFC').toLocaleLowerCase('nb-NO').trim().replace(/\s+/gu,' ').replace(/[.!]$/u,'');
  const commands={'gjør klippet kortere':{operation:'trim',edge:'end',delta:-.5},'gjør klippet lengre':{operation:'trim',edge:'end',delta:.5},'trim starten':{operation:'trim',edge:'start',delta:.5},'forleng starten':{operation:'trim',edge:'start',delta:-.5},'flytt klippet frem':{operation:'move',delta:-1},'flytt klippet tilbake':{operation:'move',delta:1}};
  let action=Object.hasOwn(commands,t)?commands[t]:null;
  const m=t.match(/^(forkort|forleng) klippet med (\d+(?:[,.]\d+)?) sekunder?$/u);
  if(m){const n=Number(m[2].replace(',','.'));action={operation:'trim',edge:'end',delta:(m[1]==='forkort'?-1:1)*n};}
  return action?preview({state,args:{clipId,...action},revision}):{status:'clarify',message:'Velg én konkret klippeendring.'};
 }
 function apply(state,args){
  const clips=edit(state,args);
  return {state:{...copy(state),clips},explanation:'Klippetidslinjen endret. Kildeopptak og replikktekst bevart. Avspilling og lydsynk må kontrolleres.'};
 }
 return {propose,preview,actions:{'film:editing-timeline':apply}};
}

// RC2 extension; wraps the original studio contract.
export function createMusicStudioRC2(base,{maxBars=8}={}){
 if(![8,16,64].includes(maxBars))throw Error('invalid arrangement limit');
 const clone=x=>JSON.parse(JSON.stringify(x));
 const maxNotes=maxBars===64?1024:256;
 const pitched=['bass','pad','lead','keys'];
 const names={bass:'bassen',pad:'paden',lead:'lead-synthen',keys:'pianoet'};
 const pitchNames={c:0,'c#':1,d:2,'d#':3,e:4,f:5,'f#':6,g:7,'g#':8,a:9,'a#':10,b:11};
 const noteNumber=s=>{const m=s.toLowerCase().match(/^([a-g]#?)([0-8])$/);return m&&Object.hasOwn(pitchNames,m[1])?12*(Number(m[2])+1)+pitchNames[m[1]]:NaN;};
 const validNote=(n,bars)=>n&&Number.isInteger(n.pitch)&&n.pitch>=24&&n.pitch<=96&&Number.isInteger(n.step)&&n.step>=0&&Number.isInteger(n.length)&&n.length>=1&&n.step+n.length<=bars*16&&Number.isFinite(n.velocity)&&n.velocity>0&&n.velocity<=1;
 const barsOf=s=>s.bars??1;
 function validate(s){
  const bars=barsOf(s);
  if(!Number.isInteger(bars)||bars<1||bars>maxBars||!Array.isArray(s.tracks))throw Error('invalid arrangement');
  base.actions['music:studio'](s,{type:'tempo',bpm:s.bpm});
  for(const t of s.tracks){const ns=t.notes??[];if(!Array.isArray(ns)||ns.length>maxNotes||ns.some(n=>!validNote(n,bars))||(!pitched.includes(t.instrument)&&ns.length))throw Error('invalid notes');}
 }
 function createProject(genre='house'){return {...base.createProject(genre),bars:1};}
 function action(state,args){
  validate(state);const next=clone(state);let explanation;
  if(args?.type==='bars'){
   if(!Number.isInteger(args.bars)||args.bars<1||args.bars>maxBars)throw Error('invalid bars');
   if(next.tracks.some(t=>(t.notes??[]).some(n=>n.step+n.length>args.bars*16)))throw Error('notes outside shortened arrangement');
   next.bars=args.bars;explanation=`Arrangement: ${barsOf(state)} → ${next.bars} takter. Trommerytmen gjentas.`;
  }else if(args?.type==='add-instrument'){
   if(!pitched.includes(args.instrument)||next.tracks.length>=32||next.tracks.some(t=>t.instrument===args.instrument)||next.tracks.some(t=>t.id===args.instrument))throw Error('invalid instrument addition');
   next.tracks.push({id:args.instrument,instrument:args.instrument,gainDb:-18,pan:0,muted:false,steps:Array(16).fill(0),notes:[]});explanation=`La til ${args.instrument} som melodispor.`;
  }else if(args?.type==='notes'){
   const t=next.tracks.find(t=>t.id===args.trackId);
   if(!t||!pitched.includes(t.instrument))throw Error('invalid melodic track');
   if(!Array.isArray(args.notes)||args.notes.length>maxNotes||args.notes.some(n=>!validNote(n,barsOf(next))))throw Error('invalid notes');
   const keys=args.notes.map(n=>n.pitch+':'+n.step);if(new Set(keys).size!==keys.length)throw Error('duplicate notes');
   t.notes=args.notes.map(n=>({pitch:n.pitch,step:n.step,length:n.length,velocity:n.velocity})).sort((a,b)=>a.step-b.step||a.pitch-b.pitch);explanation=`${t.instrument}: erstatter melodien med ${t.notes.length} noter.`;
  }else return base.actions['music:studio'](state,args);
  validate(next);return {state:next,explanation};
 }
 function propose({text,snapshot}){
  const clarify=()=>({status:'clarify',message:'Oppgi én endring, et instrument, takter eller noter med oktav (C4).'});
  if(typeof text!=='string'||text.length>300||!Number.isSafeInteger(snapshot?.revision)||snapshot.revision<0)return clarify();
  const state=snapshot.state;try{validate(state);}catch{return clarify();}
  const s=text.normalize('NFC').toLowerCase().trim().replace(/\s+/g,' ').replace(/[.!]$/,'');
  let m,args;
  if((m=s.match(/^sett arrangementet til (\d+) takter$/)))args={type:'bars',bars:Number(m[1])};
  else if((m=s.match(/^legg til (synthbass|pad|lead-synth|elektrisk piano)$/)))args={type:'add-instrument',instrument:({synthbass:'bass',pad:'pad','lead-synth':'lead','elektrisk piano':'keys'})[m[1]]};
  else if((m=s.match(/^sett (bassen|paden|lead-synthen|pianoet) til (.+)$/))){
   const track=state.tracks.filter(t=>names[t.instrument]===m[1]);
   if(track.length!==1)return clarify();
   const tokens=m[2].split(' ');if(tokens.length>barsOf(state)*4)return clarify();
   const notes=[];for(let i=0;i<tokens.length;i++){const pitches=tokens[i].split('+').map(noteNumber);if(pitches.length>4||pitches.some(p=>!Number.isFinite(p)))return clarify();for(const pitch of pitches)notes.push({pitch,step:i*4,length:4,velocity:.75});}
   args={type:'notes',trackId:track[0].id,notes};
  }else return base.propose({text,snapshot});
  try{const p=action(state,args);return JSON.stringify(p.state)===JSON.stringify(state)?{status:'no-change'}:{status:'proposal',action:'studio',args,expectedRevision:snapshot.revision,explanation:p.explanation};}catch{return clarify();}
 }
 return {...base,createProject,propose,actions:{'music:studio':action}};
}

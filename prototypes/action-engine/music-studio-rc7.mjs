// RC7 creative producer; replacement requires existing gateway confirmation.
export function createMusicStudioRC7(base){
 const clone=x=>JSON.parse(JSON.stringify(x));
 const styles={
  'melankolsk':{genre:'house',root:'a',scale:'minor',tempo:118,swing:8,bass:{wave:'triangle',cutoff:450,release:180},pad:{wave:'sine',cutoff:1600,attack:200,release:500},reverb:32,delay:12},
  'energisk':{genre:'techno',root:'d',scale:'minor',tempo:136,swing:4,bass:{wave:'sawtooth',cutoff:1300,release:90},pad:{wave:'triangle',cutoff:3500,attack:30,release:160},reverb:12,delay:8},
  'drømmende':{genre:'ambient',root:'c',scale:'major',tempo:80,swing:0,bass:{wave:'sine',cutoff:700,release:350},pad:{wave:'sine',cutoff:2200,attack:300,release:900},reverb:48,delay:24}
 };
 const variants=['grunnversjon','rolig','drivende'];
 const phrases={
 'jeg vil lage mørk, melankolsk elektronisk musikk med en varm bass, hypnotisk rytme og en langsom oppbygging':'melankolsk',
 'jeg vil lage energisk elektronisk musikk med et tydelig driv':'energisk',
 'jeg vil lage drømmende elektronisk musikk med god plass og myke klanger':'drømmende'
 };
 const asSteps=indices=>Array.from({length:16},(_,i)=>Number(indices.includes(i)));
 function build(style,variant){
  if(!Object.hasOwn(styles,style)||!variants.includes(variant))throw Error('unknown creative direction');
  const p=styles[style],action=base.actions['music:studio'];
  let state=base.createProject(p.genre);
  const change=args=>{state=action(state,args).state;};
  change({type:'bars',bars:8});
  change({type:'tempo',bpm:p.tempo+(variant==='rolig'?-8:variant==='drivende'?8:0)});
  change({type:'swing',swing:p.swing});
  change({type:'generate',kind:'bassline',root:p.root,scale:p.scale});
  change({type:'generate',kind:'chords',root:p.root,scale:p.scale});
  change({type:'synth',trackId:'bass',patch:p.bass});
  change({type:'synth',trackId:'pad',patch:p.pad});
  change({type:'mix-batch',changes:[{trackId:'bass',field:'gainDb',value:variant==='drivende'?-15:-18},{trackId:'pad',field:'gainDb',value:-20},{trackId:'pad',field:'reverb',value:p.reverb},{trackId:'pad',field:'delay',value:p.delay}]});
  state.sections=['intro','intro','vers','vers','breakdown','refreng','refreng','outro'];
  const kick=state.tracks.find(t=>t.id==='kick'),snare=state.tracks.find(t=>t.id==='snare'),hat=state.tracks.find(t=>t.id==='hat');
  const gentle=style==='drømmende'||variant==='rolig';
  const rhythm={
   kick:[[],gentle?[0]:[0,8],gentle?[0,8]:[0,4,8,12],gentle?[0,8]:[0,4,8,12],[],gentle?[0,8]:[0,4,8,12],gentle?[0,8]:[0,4,8,12],[]],
   snare:[[],[],[4,12],[4,12,15],[],[4,12],[4,12,14,15],[]],
   hat:[[],[6,14],[2,6,10,14],[2,6,10,14],[],variant==='drivende'?[0,2,4,6,8,10,12,14]:[2,6,10,14],variant==='drivende'?[0,2,4,6,8,10,12,14]:[2,6,10,14],[]]
  };
  if(style==='drømmende'){rhythm.snare=[[],[],[],[],[],[12],[12],[]];rhythm.hat=[[],[],[6,14],[6,14],[],[6,14],[6,14],[]];}
  for(const t of [kick,snare,hat])t.variations=Object.fromEntries(rhythm[t.id].map((a,i)=>[String(i+1),asSteps(a)]));
  const bass=state.tracks.find(t=>t.id==='bass');
  bass.notes=bass.notes.filter(n=>{const bar=Math.floor(n.step/16),offset=n.step%16;return bar>=1&&bar<=6&&bar!==4&&(!gentle||offset===0||offset===8);});
  const pad=state.tracks.find(t=>t.id==='pad');
  pad.notes=pad.notes.map(n=>({...n,velocity:Math.floor(n.step/16)===4?.55:Math.floor(n.step/16)===7?.45:n.velocity}));
  // Serialize/deserialize via the actual studio validators; retain all approved project fields.
  return base.deserialize(base.serialize(state));
 }
 function action(state,args){
  if(args?.type!=='creative-project')return base.actions['music:studio'](state,args);
  base.actions['music:studio'](state,{type:'tempo',bpm:state.bpm});
  const next=build(args.style,args.variant);
  return {state:next,explanation:`Erstatter aktivt prosjekt etter godkjenning. ${args.style} · ${args.variant}: ${next.bpm} BPM, ${next.bars} takter, ${next.tracks.length} spor. Intro med gradvis innføring av rytme, vers, rytmisk pause, refreng og avslutning. Bass og akkorder i ${styles[args.style].root.toUpperCase()} ${styles[args.style].scale==='minor'?'moll':'dur'}. Filtrert bass og romklang på pad. Regelbasert utkast, ikke en vurdering av lydkvalitet.`};
 }
 function propose({text,snapshot}){
  if(typeof text!=='string'||text.length>500||!Number.isSafeInteger(snapshot?.revision)||snapshot.revision<0)return {status:'clarify'};
  const s=text.normalize('NFC').toLowerCase().trim().replace(/\s+/g,' ').replace(/[.!]$/,'');
  const m=s.match(/^lag (melankolsk|energisk|drømmende) prosjekt(?: (grunnversjon|rolig|drivende))?$/);
  const style=m?.[1]??(Object.hasOwn(phrases,s)?phrases[s]:null);
  if(!style)return base.propose({text,snapshot});
  const args={type:'creative-project',style,variant:m?.[2]??'grunnversjon'};
  try{const r=action(snapshot.state,args);return {status:'proposal',action:'studio',args,expectedRevision:snapshot.revision,explanation:r.explanation};}catch{return {status:'clarify',message:'Prosjektet kunne ikke valideres.'};}
 }
 return {...base,propose,actions:{'music:studio':action},creativeOptions:()=>({styles:Object.keys(styles),variants:[...variants]})};
}

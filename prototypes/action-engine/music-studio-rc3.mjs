// RC3 mixer extension.
export function createMusicStudioRC3(base){
 const clone=x=>JSON.parse(JSON.stringify(x));
 const defaults=()=>({lowDb:0,midDb:0,highDb:0,thresholdDb:0,ratio:1,reverb:0,delay:0,delayMs:250});
 const ranges={lowDb:[-12,12],midDb:[-12,12],highDb:[-12,12],thresholdDb:[-60,0],ratio:[1,12],reverb:[0,100],delay:[0,70],delayMs:[40,800]};
 const labels={lowDb:'Bass-EQ',midDb:'Mellomtone-EQ',highDb:'Diskant-EQ',thresholdDb:'Kompressorterskel',ratio:'Kompresjonsforhold',reverb:'Romklang',delay:'Delay-miks',delayMs:'Delay-tid',gainDb:'Volum',pan:'Panorering'};
 const aliases={basstrommen:'kick',skarptrommen:'snare','hi-haten':'hat',bassen:'bass',paden:'pad','lead-synthen':'lead',pianoet:'keys',perkusjonen:'perc'};
 const fields={basseq:'lowDb',mellomtoneeq:'midDb',diskanteq:'highDb',kompressorterskel:'thresholdDb',kompresjonsforhold:'ratio',romklang:'reverb',delay:'delay',delaytid:'delayMs'};
 const inRange=(v,r)=>Number.isFinite(v)&&v>=r[0]&&v<=r[1];
 function validate(s){
  base.actions['music:studio'](s,{type:'tempo',bpm:s.bpm});
  for(const t of s.tracks)if(t.effects!==undefined){if(!t.effects||typeof t.effects!=='object'||Array.isArray(t.effects)||Object.keys(t.effects).some(k=>!Object.hasOwn(ranges,k))||Object.entries(t.effects).some(([k,v])=>!inRange(v,ranges[k])))throw Error('invalid effects');}
 }
 const effects=t=>({...defaults(),...t.effects});
 function action(state,args){
  validate(state);
  if(args?.type!=='mix-batch')return base.actions['music:studio'](state,args);
  if(!Array.isArray(args.changes)||args.changes.length<1||args.changes.length>12)throw Error('invalid mix batch');
  const next=clone(state),lines=[],seen=new Set();
  for(const c of args.changes){
   const t=next.tracks.find(t=>t.id===c?.trackId);
   if(!t||!Object.hasOwn(labels,c.field))throw Error('invalid mix target');
   const key=t.id+':'+c.field;if(seen.has(key))throw Error('duplicate mix target');seen.add(key);
   const range=c.field==='gainDb'?[-60,0]:c.field==='pan'?[-100,100]:ranges[c.field];
   if(!inRange(c.value,range)||(c.field==='pan'&&!Number.isInteger(c.value)))throw Error('invalid mix value');
   const original=c.field==='gainDb'||c.field==='pan'?t[c.field]:effects(t)[c.field];
   if(original===c.value)continue;
   if(c.field==='gainDb'||c.field==='pan')t[c.field]=c.value;
   else t.effects={...effects(t),[c.field]:c.value};
   const unit=c.field.endsWith('Db')?' dB':c.field==='delayMs'?' ms':['reverb','delay','pan'].includes(c.field)?' %':':1';
   lines.push(t.id+' · '+labels[c.field]+': '+original+' → '+c.value+unit);
  }
  validate(next);return {state:next,explanation:lines.join('\n')||'Ingen endring nødvendig.'};
 }
 function propose({text,snapshot}){
  const clarify=()=>({status:'clarify',message:'Oppgi spor og konkrete miksverdier. Flere endringer kan skilles med semikolon.'});
  if(typeof text!=='string'||text.length>500||!Number.isSafeInteger(snapshot?.revision)||snapshot.revision<0)return clarify();
  const state=snapshot.state;try{validate(state);}catch{return clarify();}
  const s=text.normalize('NFC').toLowerCase().trim().replace(/\s+/g,' ').replace(/[.!]$/,'');
  const find=alias=>{const a=Object.hasOwn(aliases,alias)?aliases[alias]:null;const matches=state.tracks.filter(t=>t.instrument===a);return matches.length===1?matches[0]:null;};
  let changes=[];
  if(s==='bassen er for dominerende, og jeg vil ha mer rom rundt melodien'){
   const bass=find('bassen'),melody=state.tracks.filter(t=>['lead','keys','pad'].includes(t.instrument)&&(t.notes??[]).length>0);
   if(!bass||melody.length!==1)return clarify();
   changes=[{trackId:bass.id,field:'gainDb',value:Math.max(-60,bass.gainDb-3)},{trackId:melody[0].id,field:'reverb',value:Math.min(100,effects(melody[0]).reverb+20)}];
  }else{
   const parts=s.split(';').map(p=>p.trim());
   for(const part of parts){
    let m=part.match(/^sett (basseq|mellomtoneeq|diskanteq|kompressorterskel|kompresjonsforhold|romklang|delay|delaytid) på ([\p{L}-]+) til (-?\d+(?:[,.]\d+)?) ?(db|%|ms|:1)$/u);
    if(m){
     const field=fields[m[1]],track=find(m[2]),unit=field.endsWith('Db')?'db':field==='ratio'?':1':field==='delayMs'?'ms':'%';
     if(!track||m[4]!==unit)return clarify();
     changes.push({trackId:track.id,field,value:Number(m[3].replace(',','.'))});continue;
    }
    m=part.match(/^panorer ([\p{L}-]+) til (-?\d+) ?%$/u);
    if(m){const track=find(m[1]);if(!track)return clarify();changes.push({trackId:track.id,field:'pan',value:Number(m[2])});continue;}
    const p=base.propose({text:part,snapshot});
    if(parts.length===1)return p;
    if(p.status!=='proposal'||p.args.type!=='gain')return clarify();
    changes.push({trackId:p.args.trackId,field:'gainDb',value:p.args.gainDb});
   }
  }
  try{const p=action(state,{type:'mix-batch',changes});return JSON.stringify(state)===JSON.stringify(p.state)?{status:'no-change'}:{status:'proposal',action:'studio',args:{type:'mix-batch',changes},expectedRevision:snapshot.revision,explanation:p.explanation};}catch{return clarify();}
 }
 return {...base,propose,actions:{'music:studio':action},effects};
}

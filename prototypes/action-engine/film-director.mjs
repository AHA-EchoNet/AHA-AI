// Compatible with FilmWork PR 1103 snapshot e8ce0e1f; host owns authorization, rendering and revision checks.
export function createDirectorAssistant({directions,gestures,motions,blocking,copy}){
  if(typeof copy!=='function')throw Error('missing copy');
  const catalog=(items)=>new Set(items.map(x=>x.id));
  const d=catalog(directions),g=catalog(gestures),m=catalog(motions),b=catalog(blocking);
  function lineAt(scene,index){
    if(!scene||!Array.isArray(scene.lines)||scene.lines.length<1||scene.lines.length>8||!Number.isInteger(index)||index<0||index>=scene.lines.length)throw Error('invalid shot');
    const line=scene.lines[index];
    if(!['A','B'].includes(line.role))throw Error('invalid role');
    return line;
  }
  const phrases=[
    ['spill mer tilbakeholdent','direction','guarded'],['spill mer urolig','direction','uneasy'],
    ['spill mer nysgjerrig','direction','curious'],['spill mer besluttsomt','direction','resolved'],
    ['spill nøytralt','direction','neutral'],['vis nervøsitet','gesture','nervous'],
    ['vis sinne','gesture','anger'],['vis usikkerhet','gesture','uncertain'],
    ['lytt aktivt','gesture','listen'],['vær rolig og åpen','gesture','calm'],
    ['stå stille','motion','hold'],['vink','motion','wave'],
    ['skap avstand mellom skuespillerne','blocking','distance'],
    ['la skuespillerne stå i konfrontasjon','blocking','confrontation'],
    ['bruk samtaleposisjon','blocking','dialogue']
  ];
  function validate(scene,{index,role,field,value}){
    const line=lineAt(scene,index);
    if(!['A','B'].includes(role))throw Error('invalid target role');
    if(field==='direction'){
      if(role!==line.role)throw Error('direction applies to active role');
      if(!d.has(value))throw Error('unsupported direction');
      return {key:'direction',before:line.direction,scope:'shot'};
    }
    if(field==='gesture'){
      if(!g.has(value))throw Error('unsupported gesture');
      return {key:'gesture'+role,before:line['gesture'+role],scope:'shot'};
    }
    if(field==='motion'){
      if(role!==line.role)throw Error('motion applies to active role');
      if(!m.has(value)||!['hold','wave'].includes(value))throw Error('movement target required');
      return {key:'motion',before:line.motion,scope:'shot'};
    }
    if(field==='blocking'){
      if(!b.has(value))throw Error('unsupported blocking');
      return {key:'blocking',before:scene.blocking,scope:'scene'};
    }
    throw Error('unsupported field');
  }
  function propose({scene,index,role,text,revision}){
    if(typeof text!=='string'||text.length>240||!Number.isSafeInteger(revision)||revision<0)return {status:'clarify'};
    const normalized=text.normalize('NFC').trim().toLocaleLowerCase('nb-NO').replace(/\s+/gu,' ').replace(/[.!]$/u,'');
    const p=phrases.find(x=>x[0]===normalized);
    if(!p)return {status:'clarify',message:'Velg en konkret spillestil, gest, bevegelse eller sceneplassering. Fri blikkstyring og nøyaktige pauser krever egne kontroller.'};
    const args={index,role,field:p[1],value:p[2]};
    try{
      const v=validate(scene,args);
      if(v.before===args.value)return {status:'no-change'};
      const line=lineAt(scene,index);
      const caveat=args.field==='gesture'&&['walk','run','wave'].includes(line.motion)?'Bevegelsesmotoren kan begrense armgesten.':args.field==='blocking'?'Dette endrer grunnplasseringen i hele scenen.':args.field==='motion'?'Dette kan endre utgangsposisjonen for senere klipp.':'';
      return {status:'proposal',action:'director-cue',args,expectedRevision:revision,before:v.before,after:args.value,scope:v.scope,caveat};
    }catch(e){return {status:'clarify',message:e.message};}
  }
  function apply(state,args){
    const v=validate(state?.scene,args);
    if(v.before===args.value)throw Error('no change');
    const next=copy(state);
    if(v.scope==='scene')next.scene.blocking=args.value;
    else next.scene.lines[args.index][v.key]=args.value;
    return {state:next,explanation:`${v.scope==='scene'?'Hele scenen':'Klipp '+(args.index+1)}: ${v.key} ${v.before} → ${args.value}. Bruk FilmWorks avspilling for å vurdere resultatet.`};
  }
  return {propose,actions:{'film:director-cue':apply}};
}

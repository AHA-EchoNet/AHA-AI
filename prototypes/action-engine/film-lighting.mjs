// FilmWork PR 1103 e8ce0e1f normalizeLook contract; host owns authorization, revision and rendering.
export function createLightingAssistant({looks,copy}){
 if(!Array.isArray(looks)||typeof copy!=='function')throw Error('missing dependencies');
 const ids=new Set(looks.map(l=>l.id));
 const limits={exposure:[-1,1],keyPower:[.1,1],fillPower:[0,1],bounce:[0,1],softness:[0,1]};
 function shot(scene,index){
  if(!Array.isArray(scene?.lines)||scene.lines.length<1||scene.lines.length>8||!Number.isInteger(index)||index<0||index>=scene.lines.length||!scene.lines[index]?.cameraSetup)throw Error('invalid shot');
  return scene.lines[index].cameraSetup;
 }
 function changesFor(scene,edits){
  if(!Array.isArray(edits)||edits.length<1||edits.length>8)throw Error('invalid edits');
  const used=new Set(),changes=[];
  for(const e of edits){
   const current=shot(scene,e.index);
   if(used.has(e.index))throw Error('duplicate shot');used.add(e.index);
   if(!e.patch||typeof e.patch!=='object'||Array.isArray(e.patch)||!Object.keys(e.patch).length)throw Error('invalid patch');
   for(const [field,value] of Object.entries(e.patch)){
    if(field==='look'){if(!ids.has(value))throw Error('unknown look');}
    else if(Object.hasOwn(limits,field)){const [lo,hi]=limits[field];if(!Number.isFinite(value)||value<lo||value>hi)throw Error('out of range');}
    else throw Error('unsupported lighting field');
    if(!Object.hasOwn(current,field))throw Error('unnormalized lighting');
    if(current[field]!==value)changes.push({index:e.index,field,before:current[field],after:value});
   }
  }
  return changes;
 }
 function preview({scene,edits,revision}){
  if(!Number.isSafeInteger(revision)||revision<0)return {status:'clarify',message:'Oppdater scenen først.'};
  try{
   const changes=changesFor(scene,edits);
   if(!changes.length)return {status:'no-change'};
   return {status:'proposal',action:'lighting-shots',args:{edits:copy(edits)},expectedRevision:revision,changes,scope:'shot-lighting-only',caveat:'Lysvirkningen må vurderes i avspillingen. Eksponering påvirker hele bildet, og mykhet avhenger av rendereren.'};
  }catch(e){return {status:'clarify',message:e.message};}
 }
 function parse(text,c){
  const t=text.normalize('NFC').trim().toLocaleLowerCase('nb-NO').replace(/\s+/gu,' ').replace(/[.!]$/u,'');
  const presets={'bruk varmt fargeuttrykk':{look:'warm'},'bruk kaldt fargeuttrykk':{look:'cool'},'bruk sort-hvitt':{look:'noir'},'bruk mykt fargeuttrykk':{look:'soft'},'bruk originalt fargeuttrykk':{look:'original'},'gjør lyset mykere':{softness:1},'gjør lyset hardere':{softness:.2},'fjern utfyllingslyset':{fillPower:0},'øk det reflekterte lyset':{bounce:Math.min(1,c.bounce+.15)},'gjør bildet mørkere':{exposure:Math.max(-1,c.exposure-.25)},'gjør bildet lysere':{exposure:Math.min(1,c.exposure+.25)},'øk hovedlyset':{keyPower:Math.min(1,c.keyPower+.15)},'demp utfyllingslyset':{fillPower:Math.max(0,c.fillPower-.15)},'øk utfyllingslyset':{fillPower:Math.min(1,c.fillPower+.15)}};
  if(Object.hasOwn(presets,t))return presets[t];
  if(t==='gjør bildet mørkere men behold hovedlyset')return {exposure:Math.max(-1,c.exposure-.25),keyPower:c.keyPower};
  const p=t.match(/^sett (hovedlyset|utfyllingslyset|reflektert lys|mykheten) til (\d+(?:[,.]\d+)?) prosent$/u);
  if(p){const f={'hovedlyset':'keyPower','utfyllingslyset':'fillPower','reflektert lys':'bounce','mykheten':'softness'}[p[1]];return {[f]:Number(p[2].replace(',','.'))/100};}
  const e=t.match(/^sett eksponeringen til (-?\d+(?:[,.]\d+)?)$/u);
  if(e)return {exposure:Number(e[1].replace(',','.'))};
  return null;
 }
 function propose({scene,index,text,revision}){
  if(typeof text!=='string'||text.length>250)return {status:'clarify'};
  try{const patch=parse(text,shot(scene,index));return patch?preview({scene,edits:[{index,patch}],revision}):{status:'clarify',message:'Velg en konkret lysjustering. Fri plassering av lyskilder støttes ikke av denne adapteren.'};}
  catch(e){return {status:'clarify',message:e.message};}
 }
 function apply(state,args){
  const changes=changesFor(state?.scene,args?.edits);
  if(!changes.length)throw Error('no change');
  const next=copy(state);
  for(const c of changes)next.scene.lines[c.index].cameraSetup[c.field]=c.after;
  return {state:next,explanation:`${changes.length} lys- og fargeinnstillinger endret i ${new Set(changes.map(c=>c.index)).size} klipp. Kamera, fokus, dialog og skuespillerinstruksjoner er bevart.`};
 }
 return {propose,preview,actions:{'film:lighting-shots':apply}};
}

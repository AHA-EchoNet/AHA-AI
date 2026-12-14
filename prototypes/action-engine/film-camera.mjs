// FilmWork PR 1103 e8ce0e1f camera contract; host owns authorization, revision and rendering.
export function createCameraAssistant({modes,lenses,copy}){
 if(!Array.isArray(modes)||!Array.isArray(lenses)||typeof copy!=='function')throw Error('missing camera dependencies');
 const modeIds=new Set(modes.map(x=>x.id)),lensIds=new Set(lenses);
 const limits={angle:[-35,35],height:[-.35,.65],distance:[.8,5.5],amount:[0,1],x:[-1.35,1.35],y:[.65,2.65],z:[.65,5.5]};
 const has=(obj,k)=>Object.hasOwn(obj,k);
 function shot(scene,index){
  if(!scene||!Array.isArray(scene.lines)||scene.lines.length<1||scene.lines.length>8||!Number.isInteger(index)||index<0||index>=scene.lines.length)throw Error('invalid shot');
  const line=scene.lines[index];
  if(!line.cameraSetup||!['wide','A','B'].includes(line.camera))throw Error('invalid camera state');
  return line;
 }
 function validated(scene,edits){
  if(!Array.isArray(edits)||edits.length<1||edits.length>8)throw Error('invalid edits');
  const seen=new Set();
  return edits.map(e=>{
   const line=shot(scene,e.index);
   if(seen.has(e.index))throw Error('duplicate shot');
   seen.add(e.index);
   if(!e.patch||typeof e.patch!=='object'||Array.isArray(e.patch)||!Object.keys(e.patch).length)throw Error('invalid patch');
   const changes=[];
   for(const [k,v] of Object.entries(e.patch)){
    if(k==='camera'){if(!['wide','A','B'].includes(v))throw Error('invalid subject');}
    else if(k==='mode'){if(!modeIds.has(v))throw Error('invalid mode');}
    else if(k==='lens'){if(!lensIds.has(v))throw Error('invalid lens');}
    else if(has(limits,k)){const [lo,hi]=limits[k];if(!Number.isFinite(v)||v<lo||v>hi)throw Error('out of range');}
    else throw Error('unsupported camera field');
    if(k!=='camera'&&!has(line.cameraSetup,k))throw Error('camera must be normalized');
    const before=k==='camera'?line.camera:line.cameraSetup[k];
    if(before!==v)changes.push({index:e.index,field:k,before,after:v});
   }
   return changes;
  }).flat();
 }
 function preview({scene,edits,revision}){
  if(!Number.isSafeInteger(revision)||revision<0)return {status:'clarify',message:'Oppdater scenen først.'};
  try{
   const changes=validated(scene,edits);
   if(!changes.length)return {status:'no-change'};
   return {status:'proposal',action:'camera-shots',args:{edits:copy(edits)},expectedRevision:revision,changes,scope:'camera-only',caveat:'Utsnitt og bevegelse må vurderes i avspillingen. Kameraets bane begrenses av scenemotoren.'};
  }catch(e){return {status:'clarify',message:e.message};}
 }
 function parse(text,line){
  const t=text.normalize('NFC').trim().toLocaleLowerCase('nb-NO').replace(/\s+/gu,' ').replace(/[.!]$/u,'');
  const moves={'følg motivet':'follow','lås kameraet':'locked','bruk panorering':'pan','kjør inn':'push','kjør ut':'pull','bruk sidekjøring':'truck','bruk buekjøring':'arc'};
  if(has(moves,t))return {mode:moves[t]};
  if(t==='kjør forsiktig inn')return {mode:'push',amount:.25};
  if(t==='kjør forsiktig ut')return {mode:'pull',amount:.25};
  if(t==='bruk totalbilde')return {camera:'wide',lens:28,distance:3.9,mode:'locked'};
  const close=t.match(/^bruk nærbilde av ([ab])$/u);
  if(close)return {camera:close[1].toUpperCase(),lens:70,distance:1.4,mode:'locked'};
  const follow=t.match(/^følg skuespiller ([ab])$/u);
  if(follow)return {camera:follow[1].toUpperCase(),mode:'follow'};
  const lens=t.match(/^bruk (\d+) mm(?: objektiv)?$/u);
  if(lens)return {lens:Number(lens[1])};
  const angle=t.match(/^sett kameravinkelen til (-?\d+(?:[,.]\d+)?) grader$/u);
  if(angle)return {angle:Number(angle[1].replace(',','.'))};
  const distance=t.match(/^sett kameraavstanden til (\d+(?:[,.]\d+)?) meter$/u);
  if(distance)return {distance:Number(distance[1].replace(',','.'))};
  if(t==='hev kameraet'&&Number.isFinite(line.cameraSetup.height))return {height:Math.min(.65,line.cameraSetup.height+.1)};
  if(t==='senk kameraet'&&Number.isFinite(line.cameraSetup.height))return {height:Math.max(-.35,line.cameraSetup.height-.1)};
  return null;
 }
 function propose({scene,index,text,revision}){
  if(typeof text!=='string'||text.length>250)return {status:'clarify'};
  try{const patch=parse(text,shot(scene,index));if(!patch)return {status:'clarify',message:'Velg ett klipp og én konkret kamerainstruksjon.'};return preview({scene,edits:[{index,patch}],revision});}
  catch(e){return {status:'clarify',message:e.message};}
 }
 function apply(state,args){
  const changes=validated(state?.scene,args?.edits);
  if(!changes.length)throw Error('no change');
  const next=copy(state);
  for(const c of changes){const l=next.scene.lines[c.index];if(c.field==='camera')l.camera=c.after;else l.cameraSetup[c.field]=c.after;}
  return {state:next,explanation:`${changes.length} kamerainnstillinger endret i ${new Set(changes.map(c=>c.index)).size} klipp. Replikker, skuespillerinstruksjoner og lys er bevart.`};
 }
 return {propose,preview,actions:{'film:camera-shots':apply}};
}

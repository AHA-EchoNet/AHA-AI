// FilmMaker script adapter for FilmWork's Script and Scene contracts. No dialogue generation or aesthetic grading.
export function createScriptAssistant({sceneFunctions,clone}){
 if(!Array.isArray(sceneFunctions)||typeof clone!=='function')throw Error('invalid dependencies');
 const catalog=new Map(sceneFunctions.map(f=>[f.id,f]));
 const fields=['mood','title','pacing','conflictLevel','emotionalWeight','functionId'];
 function inspect(state){
  if(!state?.script||!Array.isArray(state.scenes)||!Array.isArray(state.script.sceneIds)||!Array.isArray(state.script.characterIds)||new Set(state.script.sceneIds).size!==state.script.sceneIds.length)throw Error('invalid script');
  const byId=new Map(state.scenes.map(s=>[s.id,s]));
  if(byId.size!==state.scenes.length||state.script.sceneIds.some(id=>!byId.has(id))||byId.size!==state.script.sceneIds.length)throw Error('scene mismatch');
  return state.script.sceneIds.map(id=>byId.get(id));
 }
 function review(state){
  const scenes=inspect(state);
  return {readOnly:true,sceneCount:scenes.length,questions:scenes.map((s,i)=>{
   const f=catalog.get(s.functionId);
   const questions=[];
   if(!f)questions.push('Hva er scenens dramaturgiske funksjon?');
   else if(f.typicalRisk)questions.push(f.typicalRisk);
   if(i>0&&scenes[i-1].functionId===s.functionId)questions.push('Hva tilfører denne scenen som den forrige ikke allerede gjør? Gjentakelse kan også være et bevisst grep.');
   if(!s.characterIds.length)questions.push('Er fraværet av karakterer et bevisst visuelt grep?');
   if(s.characterIds.some(id=>!state.script.characterIds.includes(id)))questions.push('Kontroller at alle karakterer er registrert i manuset.');
   return {sceneId:s.id,title:s.title,purpose:f?.purpose??null,questions};
  })};
 }
 function validate(field,value){
  if(!fields.includes(field))throw Error('unsupported field');
  if(field==='functionId'){if(!catalog.has(value))throw Error('unknown scene function');}
  else if(field==='title'||field==='mood'){if(typeof value!=='string'||!value.trim()||value.length>200)throw Error('invalid text');}
  else if(!Number.isInteger(value)||value<0||value>100)throw Error('invalid scene dial');
 }
 function action(state,args){
  const scenes=inspect(state);
  const scene=scenes.find(s=>s.id===args?.sceneId);
  if(!scene)throw Error('unknown scene');
  validate(args.field,args.value);
  if(scene[args.field]===args.value)throw Error('no change');
  const next=clone(state);
  next.scenes=next.scenes.map(s=>s.id===scene.id?{...s,[args.field]:args.value}:s);
  if(!Number.isSafeInteger(next.script.draftNumber)||next.script.draftNumber<1||next.script.draftNumber===Number.MAX_SAFE_INTEGER)throw Error('invalid draft');
  next.script={...next.script,draftNumber:next.script.draftNumber+1};
  return {state:next,explanation:`Scene «${scene.title}»: ${args.field} endret fra ${scene[args.field]} til ${args.value}. Dette endrer manusmodellen, ikke innspilt video.`};
 }
 function propose({state,sceneId,text,revision}){
  if(!Number.isSafeInteger(revision)||revision<0||typeof text!=='string'||text.length>250)return {status:'clarify'};
  const s=inspect(state).find(s=>s.id===sceneId);
  if(!s)return {status:'clarify'};
  const t=text.normalize('NFC').trim().toLocaleLowerCase('nb-NO').replace(/[.!]$/u,'');
  let field,value;
  if(t==='senk tempoet'||t==='gjør scenen langsommere'){field='pacing';value=Math.max(0,s.pacing-10);}
  else if(t==='øk tempoet'){field='pacing';value=Math.min(100,s.pacing+10);}
  else if(t==='øk konfliktnivået'){field='conflictLevel';value=Math.min(100,s.conflictLevel+10);}
  else if(t==='demp konfliktnivået'){field='conflictLevel';value=Math.max(0,s.conflictLevel-10);}
  else if(t==='øk den emosjonelle vekten'){field='emotionalWeight';value=Math.min(100,s.emotionalWeight+10);}
  else return {status:'clarify',message:'Velg én konkret scenejustering. Dialog og kamerastyring er ikke støttet her.'};
  validate(field,value);
  if(s[field]===value)return {status:'no-change'};
  return {status:'proposal',action:'script-scene',args:{sceneId,field,value},expectedRevision:revision,before:s[field],after:value,scope:'script-model-only'};
 }
 return {review,propose,actions:{'film:script-scene':action}};
}

// Host injects FilmWork data and existing apply*Decision functions. No video rendering or live integration.
export function createFilmPostAdapter({data,apply}){
 const types=['edit','sound','music','color'];
 const registry=new Map();
 for(const type of types){
  if(!Array.isArray(data?.[type+'Decisions'])||typeof apply?.[type]!=='function')throw Error('missing film dependency');
  for(const d of data[type+'Decisions']){
   if(!d||d.type!==type||typeof d.id!=='string'||!d.id||registry.has(d.id)||typeof d.description!=='string'||!Number.isFinite(d.cost)||d.cost<0)throw Error('invalid decision catalog');
   registry.set(d.id,{...d,statChanges:{...d.statChanges}});
  }
 }
 const phrases=[
  ['behold lange tagninger','edit_preserve_long_takes'],['stram opp andre akt','edit_tighten_middle_act'],
  ['bruk montasje','edit_montage_acceleration'],['gjør dialogen tydeligere','sound_dialogue_clarity'],
  ['bruk stillhet for spenning','sound_silence_tension'],['bruk mindre filmmusikk','music_minimal_score'],
  ['bruk tilbakevendende musikalsk motiv','music_recurring_motif'],['bruk naturlige farger','color_naturalistic_grade'],
  ['gi filmen et kaldere urbant uttrykk','color_cold_urban_palette'],['bruk noir-kontrast','color_high_contrast_noir']
 ];
 function propose({text,plan,revision}){
  if(typeof text!=='string'||!Number.isSafeInteger(revision)||revision<0||!plan||plan.status==='locked')return {status:'clarify'};
  const normalized=text.normalize('NFC').toLocaleLowerCase('nb-NO').trim().replace(/\s+/gu,' ').replace(/[.!]$/u,'');
  const id=phrases.find(([p])=>p===normalized)?.[1];
  const d=registry.get(id);
  if(!d)return {status:'clarify'};
  if(!Array.isArray(plan[d.type+'DecisionIds']))throw Error('invalid plan');
  if(plan[d.type+'DecisionIds'].includes(id))return {status:'no-change'};
  return {status:'proposal',action:'post-decision',args:{decisionId:id},expectedRevision:revision,title:d.title,description:d.description,scope:'production-plan-only'};
 }
 function action(state,args){
  const plan=state?.plan;
  if(!plan||typeof plan.projectId!=='string'||plan.status==='locked')throw Error('plan unavailable or locked');
  const d=registry.get(args?.decisionId);
  if(!d)throw Error('unknown film decision');
  const list=plan[d.type+'DecisionIds'];
  if(!Array.isArray(list))throw Error('invalid plan');
  if(list.includes(d.id))throw Error('already applied');
  const result=apply[d.type](plan,{...d,statChanges:{...d.statChanges}});
  if(!result||result.alreadyApplied!==false||result.decisionId!==d.id||result.plan?.projectId!==plan.projectId||result.plan?.id!==plan.id||!result.plan?.[d.type+'DecisionIds']?.includes(d.id))throw Error('invalid film engine result');
  return {state:{...state,plan:result.plan},explanation:`${d.title}: ${d.description} Dette er et valg i postproduksjonsplanen, ikke en endring av ferdig videomateriale.`};
 }
 return {propose,actions:{'film:post-decision':action},decisionIds:()=>[...registry.keys()]};
}

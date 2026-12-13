// Host injects authenticated access, clone and existing FM engine functions. No save writes.
export function createFmAdvisor({authorize,read,rankPlans,rehabPath,availability,postMatch,clone}){
 if([authorize,read,rankPlans,rehabPath,availability,postMatch,clone].some(f=>typeof f!=='function'))throw Error('missing dependency');
 const modes=['league','scenario','national'];
 const topics=['tactics','rehabilitation','post-match'];
 const validText=x=>typeof x==='string'&&x.trim()!=='';
 const pickText=x=>Array.isArray(x)?x.filter(validText).slice(0,5):[];
 return function advise({actor,project,mode,topic}){
  if(!validText(actor)||!validText(project)||!modes.includes(mode)||!topics.includes(topic))throw Error('invalid request');
  const context={world:'fm',project,mode};
  if(authorize(actor,'fm:read',context)!==true)throw Error('forbidden');
  const snapshot=clone(read(context));
  if(!snapshot||snapshot.project!==project||snapshot.mode!==mode||!Number.isSafeInteger(snapshot.revision)||snapshot.revision<0)throw Error('invalid snapshot');
  const envelope={topic,context,revision:snapshot.revision,readOnly:true};
  if(topic==='tactics'){
   const t=snapshot.tactics;
   if(!t||!Array.isArray(t.plans)||!t.plans.length||!t.currentPlan||!t.opponent||!t.tacticalProfile||!validText(t.gameState))return {...envelope,status:'insufficient-data'};
   const ranked=rankPlans(t.plans,{currentPlan:t.currentPlan,gameState:t.gameState,opponent:t.opponent,tacticalProfile:t.tacticalProfile,tacticalProfilesByPlan:t.tacticalProfilesByPlan});
   if(!Array.isArray(ranked))throw Error('invalid engine result');
   const allowed=new Set(t.plans.map(p=>p.id));
   const candidates=ranked.filter(r=>r?.plan&&allowed.has(r.plan.id)&&r.isCurrent!==true&&r.plan.id!==t.currentPlan.id).slice(0,3).map(r=>({planId:r.plan.id,name:r.plan.name||r.plan.id,fitsGameState:r.fitsGameState,matchupVerdict:r.matchupVerdict,matchupEdge:r.matchupEdge,distance:r.distance,sequenceStatus:r.sequenceStatus,note:r.note}));
   return {...envelope,status:'ok',source:'rankPlansForSituation',candidates,uncertainty:'Motorens vurdering er et situasjonsbilde, ikke en garanti for kamputfall.'};
  }
  if(topic==='rehabilitation'){
   const m=snapshot.medical;
   if(!m||!Array.isArray(m.conditions))return {...envelope,status:'insufficient-data'};
   const p=rehabPath(m);
   if(!p)return {...envelope,status:'no-active-path'};
   const choices=['out','bench','start'].map(id=>availability(p,id)).filter(x=>x&&['out','bench','start'].includes(x.decisionId)).map(x=>({decisionId:x.decisionId,status:x.status,label:x.label,explanation:x.explanation}));
   return {...envelope,status:'ok',source:'createMedicalRehabilitationPath / evaluateRehabilitationAvailability',playerId:p.playerId,playerName:p.playerName,stage:p.currentStage?.id,known:pickText(p.known),missing:pickText(p.missing),choices,uncertainty:'Gjelder kun spillets registrerte tilstand; ingen skade eller kampklarhet endres.'};
  }
  const m=snapshot.match;
  if(!m?.lastMatch||!m.report)return {...envelope,status:'insufficient-data'};
  const model=postMatch(m);
  if(!model)return {...envelope,status:'insufficient-data'};
  return {...envelope,status:'ok',source:'createPostMatchAnalysisModel',matchId:m.lastMatch.id,scoreLine:model.scoreLine,xgLine:model.xgLine,headline:model.headline,decisiveFactors:pickText(model.decisiveFactors),learningPoints:pickText(model.learningPoints),nextWeekSuggestions:pickText(model.nextWeekSuggestions)};
 };
}

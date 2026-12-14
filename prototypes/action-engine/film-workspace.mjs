import {filmJournalCommand,createFilmRevisionJournal} from "./film-revision-journal.mjs";
import {filmRevisionCommand,buildFilmRevisionPlan,REVISION_AREAS} from "./film-revision-plan.mjs";
import {filmAlternativesCommand,reviewFilmAlternatives} from "./film-creative-alternatives.mjs";
import {filmStructureCommand,reviewFilmStructure} from "./film-structure-review.mjs";
import {characterContinuityCommand,reviewCharacterContinuity} from "./film-character-continuity.mjs";
import {characterDynamicsCommand,reviewCharacterDynamics} from "./film-character-dynamics.mjs";
import {dialogueDramaturgyCommand,reviewDialogueDramaturgy,planDialogueDirection} from "./film-dialogue-dramaturgy.mjs";
import {parseSceneTeamCommand,planSceneTeam} from "./film-scene-team.mjs";
import {planScenePerformance} from "./film-scene-performance.mjs";
// Stage-specific transactions; host owns atomic storage, authorization and timing evidence.
export function createFilmWorkspace({read,write,authorize,copy,teamFactory,adapters,journalStorage,now=Date.now,ttlMs=300000}){
 if([read,write,authorize,copy,teamFactory,now].some(f=>typeof f!=='function')||!Number.isSafeInteger(ttlMs)||ttlMs<1)throw Error('invalid dependencies');
 const kinds={director:'film:director-cue',camera:'film:camera-shots',lighting:'film:lighting-shots',sound:'film:sound-mix',script:'film:script-scene',editing:'film:editing-timeline',post:'film:post-decision'};
 const actions={};
 for(const [k,key] of Object.entries(kinds)){if(typeof adapters?.[k]?.actions?.[key]!=='function'||typeof adapters[k].propose!=='function')throw Error('missing specialist '+k);actions[key]=adapters[k].actions[key];}
 if(typeof adapters?.mentor?.advise!=='function')throw Error('missing mentor');
 const live=new Set(['director','camera','lighting','sound']);
 const team=teamFactory({read,write,authorize:(actor,key,context)=>authorize(actor,'film:workspace',context)===true&&authorize(actor,key,context)===true,copy,actions,now,ttlMs});
 const pending=new Map(),receipts=new Map();let sequence=0;
 const eq=(a,b)=>{if(Object.is(a,b))return true;if(a===null||b===null||typeof a!=='object'||typeof b!=='object'||Array.isArray(a)!==Array.isArray(b))return false;const x=Object.keys(a),y=Object.keys(b);return x.length===y.length&&x.every(k=>Object.hasOwn(b,k)&&eq(a[k],b[k]));};
 function guard(actor,project,key){if(typeof actor!=='string'||!actor||typeof project!=='string'||!project)throw Error('invalid identity');const c={world:'film',project};if(authorize(actor,'film:workspace',c)!==true||authorize(actor,key,c)!==true)throw Error('forbidden');return c;}
 function checkRevision(revision){if(!Number.isSafeInteger(revision)||revision<0||revision>Number.MAX_SAFE_INTEGER-2)throw Error('invalid revision');}
 function snapshot(c,revision){checkRevision(revision);const s=copy(read(c));if(s?.revision!==revision||!s.state)throw Error('stale context');return s.state;}
 function sweep(){for(const m of [pending,receipts])for(const [id,p] of m)if(p.expires<=now())m.delete(id);}
 function scoped(kind,before,after,args,project){
  const expect=copy(before);
  if(kind==='script'){
   const s=expect.scenes.find(s=>s.id===args.sceneId);if(!s||!['title','mood','functionId','pacing','conflictLevel','emotionalWeight'].includes(args.field))throw Error('script scope');
   s[args.field]=args.value;expect.script.draftNumber++;
  }else if(kind==='editing'){
   if(!expect.mix||expect.mix.effect?.mute!==true)throw Error('review effect cue before editing');
   if(!Number.isFinite(expect.duration)||expect.duration!==expect.clips.reduce((sum,c)=>sum+c.end-c.start,0))throw Error('stale timeline duration');
   const i=expect.clips.findIndex(c=>c.id===args.clipId);if(i<0)throw Error('editing scope');
   if(args.operation==='trim'&&['start','end'].includes(args.edge))expect.clips[i][args.edge]+=args.delta;
   else if(args.operation==='move'&&[-1,1].includes(args.delta)&&expect.clips[i+args.delta])[expect.clips[i],expect.clips[i+args.delta]]=[expect.clips[i+args.delta],expect.clips[i]];
   else throw Error('editing scope');
  }else if(kind==='post'){
   if(expect.plan?.projectId!==project||after.plan?.projectId!==project)throw Error('wrong post project');
   const mapping={edit:'editing',sound:'sound',music:'music',color:'color'};
   const matches=Object.keys(mapping).filter(k=>Array.isArray(after.plan?.[k+'DecisionIds'])&&eq(after.plan[k+'DecisionIds'],[...expect.plan[k+'DecisionIds'],args.decisionId]));
   if(matches.length!==1||!Array.isArray(after.plan.notes)||after.plan.notes.length!==expect.plan.notes.length+1||!eq(after.plan.notes.slice(0,-1),expect.plan.notes)||typeof after.plan.notes.at(-1)!=='string')throw Error('post scope');
   const k=matches[0];expect.plan[k+'DecisionIds'].push(args.decisionId);expect.plan.notes.push(after.plan.notes.at(-1));expect.plan.status=mapping[k];
  }else throw Error('unsupported stage');
  if(!eq(expect,after))throw Error('specialist exceeded stage scope');
  if(kind==='editing')expect.duration=expect.clips.reduce((sum,c)=>sum+c.end-c.start,0);
  return expect;
 }
 function propose({actor,project,revision,specialist,text,index,role,sceneId,clipId}){
  if(specialist==='film-revision-journal'){
   const mode=filmJournalCommand(text);
   if(!mode)return {status:'clarify'};
   guard(actor,project,'film:analysis:read');
   for(const area of REVISION_AREAS)guard(actor,project,'film:analysis:'+area);
   guard(actor,project,'film:revision-history:read');
   if(['baseline','checkpoint'].includes(mode))guard(actor,project,'film:revision-history:write');
   if(typeof journalStorage?.readHistory!=='function'||typeof journalStorage?.writeHistory!=='function')return {status:'missing',readOnly:true,message:'Prosjektets varige revisjonslager er ikke koblet til.'};
   const journal=createFilmRevisionJournal({read,authorize,copy,scriptReview:s=>adapters.script.review(s),readHistory:c=>journalStorage.readHistory(c),writeHistory:(c,v,next,r)=>journalStorage.writeHistory(c,v,next,r)});
   return {...journal.run({actor,project,revision,text}),scope:'film-revision-journal'};
  }
  if(specialist==='film-revision-plan'){
   if(!filmRevisionCommand(text))return {status:'clarify',message:'Velg en samlet revisjonsplan.'};
   const context=guard(actor,project,'film:analysis:read');
   for(const area of REVISION_AREAS)guard(actor,project,'film:analysis:'+area);
   const state=snapshot(context,revision);
   const scriptReview=s=>{if(typeof adapters.script.review!=='function')throw Error('missing script review');return adapters.script.review(s);};
   return {...buildFilmRevisionPlan({state,actor,project,revision,copy,scriptReview}),scope:'film-revision-plan'};
  }
  if(specialist==='film-alternatives'){
   if(!filmAlternativesCommand(text))return {status:'clarify',message:'Velg fortelleralternativer.'};
   guard(actor,project,'film:analysis:read');
   guard(actor,project,'film:analysis:script');
   const context=guard(actor,project,'film:analysis:director');
   const state=snapshot(context,revision);
   return {...reviewFilmAlternatives({state,project,revision,text,sceneId}),project,revision,scope:'film-creative-alternatives'};
  }
  if(specialist==='film-structure'){
   if(!filmStructureCommand(text))return {status:'clarify',message:'Velg dramaturgisk filmanalyse.'};
   guard(actor,project,'film:analysis:read');
   guard(actor,project,'film:analysis:script');
   const context=guard(actor,project,'film:analysis:director');
   const state=snapshot(context,revision);
   return {...reviewFilmStructure({state,project,revision}),project,revision,scope:'film-structure-review'};
  }
  if(specialist==='character-continuity'){
   if(!characterContinuityCommand(text))return {status:'clarify',message:'Velg kontinuitetsanalyse.'};
   guard(actor,project,'film:analysis:read');
   guard(actor,project,'film:analysis:script');
   const context=guard(actor,project,'film:analysis:director');
   const state=snapshot(context,revision);
   return {...reviewCharacterContinuity({state,project,revision}),project,revision,scope:'film-character-continuity'};
  }
  if(specialist==='character-dynamics'){
   if(!characterDynamicsCommand(text))return {status:'clarify',message:'Velg karakteranalyse.'};
   guard(actor,project,'film:analysis:read');
   const context=guard(actor,project,'film:analysis:script');
   const state=snapshot(context,revision);
   return {...reviewCharacterDynamics(state.scene),project,revision,scope:'current-scene-character-review'};
  }
  if(specialist==='dialogue-dramaturgy'){
   const mode=dialogueDramaturgyCommand(text);
   if(!mode)return {status:'clarify',message:'Velg analyse eller regiforslag.'};
   guard(actor,project,'film:analysis:read');
   const context=guard(actor,project,'film:analysis:script');
   if(mode==='proposal')guard(actor,project,kinds.director);
   const state=snapshot(context,revision);
   if(mode==='review')return {...reviewDialogueDramaturgy(state.scene),project,revision,scope:'current-scene'};
   const p=planDialogueDirection(state.scene);
   if(p.status!=='plan')return copy(p);
   const result=preview({actor,project,revision,steps:p.steps.map(s=>({specialist:'director',args:s.args}))});
   const {steps,...metadata}=p;
   return {...metadata,...result,scope:'dialogue-grounded-direction'};
  }
  if(specialist==='scene-team'){
   const request=parseSceneTeamCommand(text);
   if(!request||request.status!=='request')return request||{status:'clarify',message:'Velg et definert filmatisk forløp.'};
   const unlocked=['director','camera','lighting'].filter(k=>!request.preserve.includes(k));
   if(!unlocked.length)return {status:'no-change',preserve:request.preserve};
   let context;
   for(const k of unlocked)context=guard(actor,project,kinds[k]);
   const state=snapshot(context,revision),p=planSceneTeam({scene:state.scene,text});
   if(p.status!=='plan')return copy(p);
   const result=preview({actor,project,revision,steps:p.steps.map(s=>({specialist:unlocked.find(k=>kinds[k]===s.key),args:s.args}))});
   const {steps,...metadata}=p;
   return {...metadata,...result,scope:'whole-scene-team'};
  }
  if(specialist==='scene-performance'){
   const c=guard(actor,project,kinds.director),state=snapshot(c,revision);
   const p=planScenePerformance({scene:state.scene,text});
   if(p.status!=='plan')return copy(p);
   const result=preview({actor,project,revision,steps:p.steps.map(s=>({specialist:'director',args:s.args}))});
   return {...result,scope:'whole-scene',preserved:p.preserved,interpretation:p.interpretation};
  }
  if(specialist==='mentor'){guard(actor,project,'film:mentor:read');return adapters.mentor.advise({actor,project,text});}
  if(!Object.hasOwn(kinds,specialist))throw Error('unknown specialist');
  const c=guard(actor,project,kinds[specialist]),state=snapshot(c,revision);
  const p=adapters[specialist].propose({state,scene:state.scene,plan:state.plan,index,role,sceneId,clipId,text,revision});
  if(p?.status!=='proposal')return copy(p);
  if(p.action!==kinds[specialist].slice(5)||p.expectedRevision!==revision)throw Error('invalid proposal contract');
  return preview({actor,project,revision,steps:[{specialist,args:p.args}]});
 }
 function preview({actor,project,revision,steps}){
  sweep();checkRevision(revision);
  if(!Array.isArray(steps)||!steps.length||steps.length>8||steps.some(s=>!Object.hasOwn(kinds,s?.specialist)))throw Error('invalid specialists');
  for(const s of steps)guard(actor,project,kinds[s.specialist]);
  if(steps.every(s=>live.has(s.specialist))){
   const p=team.preview({actor,project,expectedRevision:revision,steps:steps.map(s=>({key:kinds[s.specialist],args:copy(s.args)}))});
   return {...p,id:'live:'+p.id,stage:'shooting-mix'};
  }
  if(steps.length!==1)throw Error('stage separation required');
  const {specialist,args}=copy(steps[0]),key=kinds[specialist],context={world:'film',project};
  if(pending.size>=100)throw Error('pending limit');
  const before=snapshot(context,revision),r=actions[key](copy(before),copy(args));
  if(!r?.state||typeof r.explanation!=='string')throw Error('invalid specialist result');
  const after=scoped(specialist,before,r.state,args,project);
  if(eq(before,after))throw Error('no change');
  const id='stage:'+ ++sequence;
  pending.set(id,{actor,project,revision,key,before,after,expires:now()+ttlMs});
  return {id,stage:specialist,status:'preview',revision,explanation:r.explanation,changes:specialist==='script'?{scene:args.sceneId,field:args.field,before:before.scenes.find(s=>s.id===args.sceneId)[args.field],after:args.value}:specialist==='editing'?{before:copy(before.clips),after:copy(after.clips),durationBefore:before.duration,durationAfter:after.duration}:{before:copy(before.plan),after:copy(after.plan)},caveat:'Endringen gjelder dette verkstedet. Ingen nye opptak eller rendring utføres.'};
 }
 function apply({actor,id}){
  if(typeof id==='string'&&id.startsWith('live:'))return {...team.apply({actor,id:id.slice(5)}),id};
  sweep();const p=pending.get(id);if(!p||p.actor!==actor)throw Error('invalid proposal');
  const c=guard(actor,p.project,p.key);if(receipts.size>=100)throw Error('receipt limit');
  if(write(c,p.revision,copy(p.after))!==true)throw Error('stale proposal');
  pending.delete(id);receipts.set(id,{...p,expires:now()+ttlMs});return {id,applied:true,revision:p.revision+1};
 }
 function undo({actor,id}){
  if(typeof id==='string'&&id.startsWith('live:'))return {...team.undo({actor,id:id.slice(5)}),id};
  sweep();const p=receipts.get(id);if(!p||p.actor!==actor)throw Error('invalid receipt');
  const c=guard(actor,p.project,p.key);if(write(c,p.revision+1,copy(p.before))!==true)throw Error('stale receipt');
  receipts.delete(id);return {id,undone:true,revision:p.revision+2};
 }
 function discard({actor,id}){
  if(typeof id==='string'&&id.startsWith('live:'))return team.discard({actor,id:id.slice(5)});
  sweep();const p=pending.get(id);if(!p||p.actor!==actor)throw Error('invalid proposal');pending.delete(id);return {discarded:true};
 }
 return {propose,preview,apply,undo,discard};
}

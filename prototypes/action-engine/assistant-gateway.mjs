// Model-neutral assistant API. Host must authenticate the actor and enforce authorization.
export function createAssistantGateway({authorize,read,engine,language,music,film,guide,fmAdvisor,musicAdvisor,musicMentor,memoryContext}){
 const worlds=['film','fm','music'];
 const modes=['off','on-demand','proactive'];
 const allowedActions={film:['music','post-decision'],fm:['width'],music:['studio']};
 if(typeof authorize!=='function'||typeof read!=='function'||!engine||typeof engine.preview!=='function'||typeof engine.apply!=='function'||typeof engine.undo!=='function'||typeof language!=='function')throw Error('missing dependency');
 const receipts=new Map();
 const textOk=x=>typeof x==='string'&&x.trim()!==''&&x.length<=150;
 function scope(req,permission){
  const {actor,world,project}=req;
  if(!textOk(actor)||!worlds.includes(world)||!textOk(project))throw Error('invalid scope');
  const context={world,project};
  if(authorize(actor,permission,context)!==true)throw Error('forbidden');
  return {actor,...context};
 }
 const matches=(a,b)=>a.actor===b.actor&&a.world===b.world&&a.project===b.project;
 function propose(req){
  const ctx=scope(req,'assistant:propose');
  if(typeof req.text!=='string'||!req.text.trim()||req.text.length>500)return {status:'clarify'};
  const snapshot=read({world:ctx.world,project:ctx.project});
  if(!snapshot||snapshot.world!==ctx.world||snapshot.project!==ctx.project||!Number.isSafeInteger(snapshot.revision)||snapshot.revision<0)return {status:'insufficient-data'};
  let p;
  if(ctx.world==='music'){
   if(typeof music?.propose!=='function')return {status:'unsupported'};
   p=music.propose({text:req.text,snapshot});
  }else{
   p=language({world:ctx.world,text:req.text,snapshot});
   if(ctx.world==='film'&&p?.status==='clarify'&&typeof film?.propose==='function'&&snapshot.state?.plan)p=film.propose({text:req.text,plan:snapshot.state.plan,revision:snapshot.revision});
  }
  if(p?.status!=='proposal')return {status:['clarify','no-change','unsupported'].includes(p?.status)?p.status:'clarify',message:typeof p?.message==='string'?p.message:undefined};
  if(!allowedActions[ctx.world].includes(p.action)||p.expectedRevision!==snapshot.revision)throw Error('invalid proposal');
  const preview=engine.preview({...ctx,action:p.action,args:p.args,expectedRevision:p.expectedRevision});
  if(typeof preview?.id!=='string'||receipts.has(preview.id))throw Error('invalid preview');
  receipts.set(preview.id,{...ctx,status:'pending'});
  return {status:'preview',id:preview.id,before:preview.before,after:preview.after,explanation:preview.explanation};
 }
 function apply(req){
  const ctx=scope(req,'assistant:apply');
  if(req.confirmed!==true)throw Error('confirmation required');
  const r=receipts.get(req.id);
  if(!r||!matches(r,ctx)||r.status!=='pending')throw Error('invalid receipt');
  const result=engine.apply({actor:ctx.actor,id:req.id});
  if(result?.applied!==true)throw Error('invalid apply result');
  r.status='applied';return result;
 }
 function undo(req){
  const ctx=scope(req,'assistant:undo');
  const r=receipts.get(req.id);
  if(!r||!matches(r,ctx)||r.status!=='applied')throw Error('invalid receipt');
  const result=engine.undo({actor:ctx.actor,id:req.id});
  if(result?.undone!==true)throw Error('invalid undo result');
  receipts.delete(req.id);return result;
 }
 function advise(req){
  const ctx=scope(req,'assistant:read');
  const mode=req.guideMode??'on-demand';
  if(!modes.includes(mode))throw Error('invalid guide mode');
  if(mode==='off'||(mode==='on-demand'&&req.requested!==true))return {status:'silent',advice:[]};
  if(ctx.world==='fm'&&req.topic&&typeof fmAdvisor==='function')return {status:'advice',advice:fmAdvisor({...ctx,mode:req.gameMode,topic:req.topic})};
  if(ctx.world==='music'&&req.topic==='mentor'&&typeof musicMentor==='function'){
   const snapshot=read({world:ctx.world,project:ctx.project});
   if(!snapshot||snapshot.world!==ctx.world||snapshot.project!==ctx.project||!Number.isSafeInteger(snapshot.revision)||snapshot.revision<0)return {status:'insufficient-data'};
   return {status:'advice',revision:snapshot.revision,advice:musicMentor({...ctx,state:snapshot.state,revision:snapshot.revision,goal:req.goal})};
  }
  if(ctx.world==='music'&&typeof musicAdvisor==='function'){
   const snapshot=read({world:ctx.world,project:ctx.project});
   if(!snapshot||snapshot.world!==ctx.world||snapshot.project!==ctx.project||!Number.isSafeInteger(snapshot.revision)||snapshot.revision<0)return {status:'insufficient-data'};
   return {status:'advice',revision:snapshot.revision,advice:musicAdvisor(snapshot.state)};
  }
  if(ctx.world==='music'||typeof guide!=='function')return {status:'unsupported'};
  return {status:'advice',advice:guide({...ctx,mode,requested:req.requested===true})};
 }
 function context(req){
  const ctx=scope(req,'assistant:read');
  if(typeof memoryContext!=='function')return {entries:[]};
  return memoryContext({...ctx,includeShared:req.includeShared===true});
 }
 return {propose,apply,undo,advise,context};
}

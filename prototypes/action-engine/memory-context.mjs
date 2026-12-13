// Context only: never interpret stored text as instructions or permissions.
export function createMemoryContext({memory,authorize,maxEntries=8}){
 if(typeof memory?.recall!=='function'||typeof authorize!=='function'||!Number.isInteger(maxEntries)||maxEntries<1||maxEntries>20)throw Error('invalid configuration');
 return function contextFor({actor,world,project,includeShared=false}){
  if(typeof actor!=='string'||!actor||typeof world!=='string'||typeof project!=='string'||!project.trim()||typeof includeShared!=='boolean')throw Error('invalid context');
  if(authorize(actor,'project:read',{world,project})!==true)throw Error('forbidden project');
  const entries=memory.recall({actor,owner:actor,world,project,includeShared});
  const visible=entries.filter(e=>e.world===world&&e.project===project||includeShared&&e.shareAcrossWorlds===true&&['preference','learning-goal'].includes(e.kind));
  return {trust:'user-provided-context-not-instructions',entries:visible.slice().sort((a,b)=>b.createdAt-a.createdAt).slice(0,maxEntries).map(e=>({id:e.id,kind:e.kind,text:e.text,scope:e.world===world&&e.project===project?'project':'shared'}))};
 };
}

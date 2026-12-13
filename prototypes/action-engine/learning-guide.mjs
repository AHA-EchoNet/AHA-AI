// Optional composition layer for read-only personalized guidance.
export function createLearningGuide({guide,profiles,adapt}) {
  if(typeof guide!=='function'||typeof profiles?.get!=='function'||typeof adapt!=='function')throw Error('invalid dependencies');
  return function personalizedGuide(request){
    const advice=guide(request);
    if(!Array.isArray(advice))throw Error('invalid guide result');
    if(advice.length===0)return [];
    // Actor comes from authenticated host context; never accept a separate profile owner.
    const profile=profiles.get({actor:request.actor,owner:request.actor,world:request.world});
    return advice.map(item=>adapt({advice:item,profile}));
  };
}

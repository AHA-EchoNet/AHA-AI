// Opt-in, in-memory learning preferences. No transcript collection or automatic skill inference.
export function createLearningProfiles({authorize}) {
  if(typeof authorize!=='function') throw Error('authorization required');
  const worlds=['film','fm','music','history','civication','art','writing'];
  const levels=['beginner','intermediate','advanced'];
  const styles=['brief','balanced','detailed'];
  const profiles=new Map();
  function guard(actor,owner){if(typeof owner!=='string'||!owner||actor!==owner||!authorize(actor,'learning:manage',{owner}))throw Error('forbidden');}
  function scope(world){if(!worlds.includes(world))throw Error('unknown world');}
  function defaults(){return {level:'beginner',style:'balanced',practiceCount:0};}
  function consent({actor,owner,enabled}){
    guard(actor,owner);
    if(typeof enabled!=='boolean')throw Error('invalid consent');
    if(!enabled)profiles.delete(owner);
    else if(!profiles.has(owner))profiles.set(owner,new Map());
    return {enabled};
  }
  function get({actor,owner,world}){
    guard(actor,owner);scope(world);
    const p=profiles.get(owner);
    return {enabled:!!p,...(p?.get(world)||defaults())};
  }
  function configure({actor,owner,world,level,style}){
    guard(actor,owner);scope(world);
    const p=profiles.get(owner);
    if(!p)throw Error('consent required');
    if(!levels.includes(level)||!styles.includes(style))throw Error('invalid preferences');
    p.set(world,{...(p.get(world)||defaults()),level,style});
    return get({actor,owner,world});
  }
  function recordPractice({actor,owner,world}){
    guard(actor,owner);scope(world);
    const p=profiles.get(owner);
    if(!p)throw Error('consent required');
    const old=p.get(world)||defaults();
    p.set(world,{...old,practiceCount:Math.min(1000000,old.practiceCount+1)});
    return get({actor,owner,world});
  }
  function exportProfile({actor,owner}){
    guard(actor,owner);
    const p=profiles.get(owner);
    return {enabled:!!p,worlds:Object.fromEntries([...(p||[])].map(([w,v])=>[w,{...v}]))};
  }
  function resetWorld({actor,owner,world}){
    guard(actor,owner);scope(world);profiles.get(owner)?.delete(world);
    return get({actor,owner,world});
  }
  return {consent,get,configure,recordPractice,exportProfile,resetWorld};
}
export function adaptAdvice({advice,profile}){
  if(!advice||typeof advice.explanation!=='string')throw Error('invalid advice');
  const level=profile?.enabled===true?profile.level:'beginner';
  const style=profile?.enabled===true?profile.style:'balanced';
  const entries={
    dialogue:{
      beginner:'Prøv å senke musikken slik at ordene blir lettere å høre.',
      intermediate:'Sammenlign dialogens tydelighet før og etter nivåjusteringen.',
      advanced:'Vurder nivåbalansen mellom musikk og dialog; nivået alene dokumenterer ikke taleforståelighet.',
      exercise:'Lytt til samme utsnitt før og etter endringen og vurder hvor tydelig dialogen er.'
    },
    'chance-creation':{
      beginner:'Prøv å bruke mer av bredden på banen for å åpne rom.',
      intermediate:'Undersøk om større angrepsbredde gir flere pasningsalternativer og bedre sjanser.',
      advanced:'Test breddejusteringen mot motstanderens forsvarsstruktur, og sammenlign sjansekvaliteten uten å anta årsakssammenheng.',
      exercise:'Sammenlign sjanser, xG og balltap før og etter en periode med justert bredde.'
    }
  };
  const entry=Object.hasOwn(entries,advice.topic)?entries[advice.topic]:null;
  const explanation=entry?.[level]||advice.explanation;
  const guidance=style==='detailed'&&entry?{explanation,exercise:entry.exercise}:style==='brief'&&entry?{explanation:entry.beginner}:{explanation};
  return {...advice,explanation:advice.explanation,guidance};
}

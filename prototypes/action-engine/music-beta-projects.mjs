// Original deterministic test productions, not mastered songs.
export function createMusicBetaProjects(studio){
 const specs=[{id:'house',name:'Midnight in Oslo',style:'melankolsk',variant:'grunnversjon',key:'A moll',bars:32,mix:'Lag varm og organisk miks',shape:'Form arrangementet som klubboppbygging'},{id:'techno',name:'Northern Pulse',style:'energisk',variant:'drivende',key:'D moll',bars:32,mix:'Lag energisk klubbmiks',shape:'Form arrangementet som klubboppbygging'},{id:'ambient',name:'Quiet Horizon',style:'drømmende',variant:'grunnversjon',key:'C dur',bars:24,mix:'Lag mørk og atmosfærisk miks',shape:'Form arrangementet som filmisk utvikling'}];
 function build(id){
  const spec=specs.find(x=>x.id===id);if(!spec)throw Error('unknown beta project');
  let state=studio.createProject();const steps=[];
  const run=text=>{const p=studio.propose({text,snapshot:{state,revision:steps.length}});if(p.status!=='proposal')throw Error(text+': '+(p.message??p.status));state=studio.actions['music:studio'](state,p.args).state;steps.push(text);};
  run('Lag '+spec.style+' prosjekt '+spec.variant);
  run('Lag melodi i '+spec.key+' i takt 3-4');
  run('Lag melodi i '+spec.key+' i takt 6-7');
  run('Sett arrangementet til '+spec.bars+' takter');
  for(let bar=9;bar<=spec.bars;bar+=8)run('Kopier takt 1-8 til takt '+bar);
  run(spec.shape);
  run(spec.mix);
  if(id!=='ambient')run('Sett sidechain på bassen til 6 dB med 100 ms release');
  run('Automatiser filter på paden i takt 1 til 800 Hz');
  run('Automatiser filter på paden i takt '+spec.bars+' til 4000 Hz');
  run('Lag diskret overgangsplan');
  run('Sett mastervolum til -3 dB');
  return {name:spec.name,state:studio.deserialize(studio.serialize(state)),steps};
 }
 return {catalog:()=>specs.map(({id,name,key,bars})=>({id,name,key,bars})),build};
}

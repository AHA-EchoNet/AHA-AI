// Whole-scene authored direction proposals. Shared AHA AI film planner.
const normalizeCommand=text=>typeof text==='string'&&text.length<=250?text.normalize('NFC').trim().toLocaleLowerCase('nb-NO').replace(/\s+/gu,' ').replace(/[.!?]$/u,''):'';
const profiles={

  "bygg opp spenningen gjennom scenen":{A:["guarded","uneasy","resolved"],B:["curious","guarded","uneasy"]},
  "la begge skuespillerne gradvis bli roligere":{A:["uneasy","guarded","neutral"],B:["guarded","neutral","neutral"]},
  "la a bli mer besluttsom og b mer urolig":{A:["guarded","curious","resolved"],B:["curious","guarded","uneasy"]}
 };
export function isScenePerformanceCommand(text){return Object.hasOwn(profiles,normalizeCommand(text));}
export function planScenePerformance({scene,text}){
 const clarify=message=>({status:"clarify",message});
 const command=normalizeCommand(text);
 if(!Object.hasOwn(profiles,command))return clarify("Velg et definert dramaturgisk forløp.");
 if(!Array.isArray(scene?.lines)||scene.lines.length<1||scene.lines.length>8||scene.lines.some(l=>!["A","B"].includes(l?.role)))return clarify("Velg en gyldig scene.");
 const steps=[],preserved=[];
 for(const role of ["A","B"]){
  const lines=scene.lines.map((line,index)=>({line,index})).filter(({line})=>line.role===role&&typeof line.text==="string"&&line.text.trim());
  for(const [i,{line,index}] of lines.entries()){
   if(line.direction!=="inherit"){preserved.push(index+1);continue;}
   const stage=lines.length===1?1:Math.round(2*i/(lines.length-1));
   steps.push({key:"film:director-cue",args:{index,role,field:"direction",value:profiles[command][role][stage]}});
  }
 }
 steps.sort((a,b)=>a.args.index-b.args.index);
 return {status:steps.length?"plan":"no-change",steps,preserved:preserved.sort((a,b)=>a-b),interpretation:"Regiforslag for valgt dramaturgisk forløp. Replikkenes betydning er ikke analysert."};
}

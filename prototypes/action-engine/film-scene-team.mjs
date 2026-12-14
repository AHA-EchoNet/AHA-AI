import {planScenePerformance as defaultPerformance} from "./film-scene-performance.mjs";
// Coordinated bounded scene recipes; no rendering or semantic film analysis.
export function parseSceneTeamCommand(text){
 if(typeof text!=="string"||text.length>600)return null;
 const parts=text.normalize("NFC").toLocaleLowerCase("nb-NO").trim().replace(/[.!?]$/u,"").split(";").map(s=>s.trim().replace(/\s+/gu," "));
 const profiles={"bygg opp spenningen med regi, kamera og lys":"tension","gjør scenen roligere med regi, kamera og lys":"calm"};
 if(!Object.hasOwn(profiles,parts[0]))return null;
 const locks={"behold kameraet":"camera","behold lyssettingen":"lighting","behold skuespillerinstruksjonene":"director","behold dialogen":"dialogue","behold manuset":"script","behold klippene":"editing","behold lydinnstillingene":"sound"};
 if(parts.slice(1).some(p=>!Object.hasOwn(locks,p)))return {status:"clarify",message:"Uavklart bevaringsregel. Ingen endringer foreslått."};
 return {status:"request",profile:profiles[parts[0]],preserve:[...new Set(parts.slice(1).map(p=>locks[p]))]};
}
export function planSceneTeam({scene,text,planScenePerformance=defaultPerformance}){
 const req=parseSceneTeamCommand(text),clarify=message=>({status:"clarify",message});
 if(!req||req.status!=="request")return req||clarify("Velg et definert filmatisk forløp.");
 if(!Array.isArray(scene?.lines)||!scene.lines.length||scene.lines.length>8||scene.lines.some(l=>!["A","B"].includes(l?.role)||!["wide","A","B"].includes(l.camera)||!l.cameraSetup))return clarify("Velg en normalisert scene.");
 const tension=req.profile==="tension",locked=new Set(req.preserve),steps=[],preserved=[],deferred=[];
 if(!locked.has("director")){
  const plan=planScenePerformance({scene,text:tension?"bygg opp spenningen gjennom scenen":"la begge skuespillerne gradvis bli roligere"});
  if(!["plan","no-change"].includes(plan.status))return plan;
  for(const role of ["A","B"]){
   const own=plan.steps.filter(s=>s.args.role===role);
   // Reserve two transaction slots for batch camera/light operations.
   const selected=own.length<=3?own:[own[0],own[Math.floor((own.length-1)/2)],own.at(-1)];
   steps.push(...selected);
   deferred.push(...own.filter(s=>!selected.includes(s)).map(s=>s.args.index+1));
  }
  preserved.push(...plan.preserved);
 }
 steps.sort((a,b)=>a.args.index-b.args.index);
 const cameras=[],lights=[],manual=[];
 for(const [index,line] of scene.lines.entries()){
  const c=line.cameraSetup,phase=scene.lines.length===1?.5:index/(scene.lines.length-1);
  if(!locked.has("camera")){
   if(c.mode==="manual"||["walk","run","wave"].includes(line.motion)){manual.push(index+1);}
   else{
    // Keep shot subject, distance, angle and movement mode; only lens and existing movement strength.
    const lens=line.camera==="wide"?28:tension?(phase<.5?50:70):(phase<.5?50:35);
    const patch={lens};
    if(["push","pull","truck","arc"].includes(c.mode))patch.amount=tension?Math.round((.2+.25*phase)*100)/100:Math.round((.3-.2*phase)*100)/100;
    const delta=Object.fromEntries(Object.entries(patch).filter(([k,v])=>c[k]!==v));
    if(Object.keys(delta).length)cameras.push({index,patch:delta});
   }
  }
  if(!locked.has("lighting")){
   // Preserve color profile and key light; adjust only fill and softness.
   const patch={fillPower:Math.round((tension?.65-.3*phase:.45+.25*phase)*100)/100,softness:Math.round((tension?.9-.2*phase:.75+.2*phase)*100)/100};
   const delta=Object.fromEntries(Object.entries(patch).filter(([k,v])=>c[k]!==v));
   if(Object.keys(delta).length)lights.push({index,patch:delta});
  }
 }
 if(cameras.length)steps.push({key:"film:camera-shots",args:{edits:cameras}});
 if(lights.length)steps.push({key:"film:lighting-shots",args:{edits:lights}});
 return {status:steps.length?"plan":"no-change",steps,profile:req.profile,preserve:req.preserve,preservedDirections:preserved.sort((a,b)=>a-b),deferredDirections:deferred.sort((a,b)=>a-b),protectedCameraShots:manual,interpretation:"Samordnet stilforslag. Kameraets motiv, posisjon og bevegelsesmodus, lysprofil, dialog og klipplengde beholdes. Regi følger valgte dramaturgiske trinn, ikke en analyse av replikkens betydning."};
}

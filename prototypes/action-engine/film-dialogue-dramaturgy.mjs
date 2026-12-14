// Transparent Norwegian dialogue cues. No semantic model, sentiment score, or invented subtext.
const normalize=t=>t.normalize("NFC").trim().toLocaleLowerCase("nb-NO").replace(/\s+/gu," ");
const commands={"analyser dramaturgien i scenen":"review","foreslå regi ut fra replikkene":"proposal"};
export function dialogueDramaturgyCommand(text){
 if(typeof text!=="string"||text.length>250)return null;
 const t=normalize(text).replace(/[.!?]$/u,"");
 return Object.hasOwn(commands,t)?commands[t]:null;
}
const patterns=[
 {kind:"explicit-refusal",re:/^(?:nei[,!. ]+)?jeg (?:nekter(?! ikke\b)|vil ikke|kan ikke)\b/u,direction:"guarded",question:"Er dette en reell avvisning, eller en nøling?"},
 {kind:"explicit-uncertainty",re:/^jeg (?:vet ikke|er usikker|er redd)\b/u,direction:"uneasy",question:"Skal usikkerheten være synlig eller skjules?"},
 {kind:"explicit-decision",re:/^(?:jeg har bestemt meg|jeg har tatt en beslutning|jeg velger å)(?=$|[\s,.!:;])/u,direction:"resolved",question:"Er beslutningen endelig, eller kan den fortsatt endres?"},
 {kind:"explicit-disclosure",re:/^(?:jeg må fortelle deg|jeg har noe å fortelle|sannheten er at)\b/u,direction:null,question:"Endrer opplysningen publikums eller medspillerens forståelse?"}
];
export function reviewDialogueDramaturgy(scene){
 if(!Array.isArray(scene?.lines)||scene.lines.length<1||scene.lines.length>8||scene.lines.some(l=>!["A","B"].includes(l?.role)||typeof l.text!=="string"||l.text.length>240||!Number.isFinite(l.duration)||l.duration<2||l.duration>10))return {status:"clarify",message:"Velg en gyldig scene med replikker og klippvarighet."};
 let time=0;const beats=[],observations=[];
 for(const [index,line] of scene.lines.entries()){
  const start=time;time+=line.duration;
  const text=normalize(line.text);
  const beat={index,role:line.role,start,end:time,kind:"unclassified",evidence:null,direction:null};
  if(!text){beat.kind="silence";beats.push(beat);continue;}
  // A question, quotation, conditional or explicit uncertainty about intent must not become a direction.
  const ambiguous=/[?"«»“”]|\b(?:hvis|dersom|kanskje|men|later som|siterer|sa at|mente at)\b/u.test(text);
  const matches=ambiguous?[]:patterns.filter(p=>p.re.test(text));
  if(matches.length===1){
   const p=matches[0];beat.kind=p.kind;beat.evidence={index,role:line.role,quote:line.text};beat.direction=p.direction;
   observations.push({kind:p.kind,evidence:beat.evidence,question:p.question});
  }else if(text.endsWith("?")){
   beat.kind="question";beat.evidence={index,role:line.role,quote:line.text};
   observations.push({kind:"question",evidence:beat.evidence,question:"Hva ønsker rollen å få vite, og hva står på spill?"});
  }else if(ambiguous)beat.kind="ambiguous";
  beats.push(beat);
 }
 const candidates=beats.filter(b=>["explicit-refusal","explicit-decision","explicit-disclosure"].includes(b.kind)).map(b=>({index:b.index,role:b.role,kind:b.kind,evidence:b.evidence,certainty:"possible",reason:"En eksplisitt replikkmarkør kan være et vendepunkt. Kontekst og konsekvens må vurderes."}));
 return {status:"review",readOnly:true,method:"bounded-norwegian-dialogue-cues",beats,observations,candidates,duration:time,limitations:["Replikkmarkører, ikke semantisk forståelse av manus.","Ironi, undertekst og emosjonell intensitet kan ikke fastslås.","Et mulig vendepunkt er ikke et bekreftet dramaturgisk vendepunkt."]};
}
export function planDialogueDirection(scene){
 const review=reviewDialogueDramaturgy(scene);if(review.status!=="review")return review;
 const steps=[],preserved=[],unresolved=[];
 for(const beat of review.beats){
  const line=scene.lines[beat.index];
  if(!beat.direction){if(beat.kind!=="silence")unresolved.push(beat.index+1);continue;}
  if(line.direction!=="inherit"){preserved.push(beat.index+1);continue;}
  steps.push({key:"film:director-cue",args:{index:beat.index,role:beat.role,field:"direction",value:beat.direction}});
 }
 return {status:steps.length?"plan":"no-change",steps,preserved,unresolved,review,interpretation:"Forslag basert på eksplisitte replikkmarkører. Vurder undertekst og alternativ spillestil før godkjenning."};
}

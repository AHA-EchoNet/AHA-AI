import {reviewDialogueDramaturgy} from "./film-dialogue-dramaturgy.mjs";
// Read-only character analysis. Quoted declarations are not verified intentions.
const norm=t=>t.normalize("NFC").trim().toLocaleLowerCase("nb-NO").replace(/\s+/gu," ");
export function characterDynamicsCommand(text){
 return typeof text==="string"&&text.length<=250&&["analyser karaktermål og undertekst","analyser karakterenes mål og relasjoner"].includes(norm(text).replace(/[.!?]$/u,""));
}
function declaredGoal(line,index){
 const text=norm(line.text);
 if(!text||/[?"«»“”]|\b(?:hvis|dersom|kanskje|men|later som|siterer|sa at|mente at)\b/u.test(text))return null;
 const match=text.match(/^jeg (vil|ønsker å|nekter å) (.+?)[.!]?$/u);
 if(!match)return null;
 let target=match[2].trim(),polarity=match[1]==="nekter å"?"against":"for";
 if(target.startsWith("ikke ")){if(match[1]!=="vil")return null;polarity="against";target=target.slice(5);}
 if(!target||/[;,:.!?]/u.test(target)||/\b(?:ikke|aldri|ingen|intet|uten)\b/u.test(target)||target.length>100)return null;
 return {index,role:line.role,target,polarity,source:"literal-declaration",evidence:{index,role:line.role,quote:line.text}};
}
export function reviewCharacterDynamics(scene){
 const review=reviewDialogueDramaturgy(scene);
 if(review.status!=="review")return review;
 const declarations=scene.lines.map(declaredGoal).filter(Boolean),roles={},tensions=[],changes=[];
 for(const role of ["A","B"]){
  const own=declarations.filter(d=>d.role===role);
  const cues=review.beats.filter(b=>b.role===role&&b.evidence).map(b=>({kind:b.kind,evidence:b.evidence}));
  const authored=scene.lines.map((l,index)=>({l,index})).filter(({l})=>l.role===role&&["neutral","guarded","curious","uneasy","resolved"].includes(l.direction)).map(({l,index})=>({index,direction:l.direction,source:"director-assigned"}));
  const baseline=["neutral","guarded","curious","uneasy","resolved"].includes(scene[role]?.direction)?scene[role].direction:null;
  roles[role]={declarations:own,cues,authored:{baseline,shots:authored},unknowns:["Indre mål og motivasjon","Følelsesmessig undertekst","Relasjonshistorie"],questions:own.length?["Er det uttalte ønsket identisk med karakterens egentlige mål?","Hva kan karakteren tape hvis ønsket ikke oppfylles?"]:["Hva forsøker karakteren å oppnå i scenen?","Hva holder karakteren tilbake?"]};
 }
 for(let i=0;i<declarations.length;i++){
  const a=declarations[i];
  for(const c of declarations.slice(i+1)){
   if(a.target!==c.target||a.polarity===c.polarity)continue;
   // Require adjacent dialogue turns for cross-role comparison.
   if(a.role!==c.role&&c.index===a.index+1)tensions.push({kind:"opposing-statements",certainty:"possible",target:a.target,evidence:[a.evidence,c.evidence],question:"Er dette en reell målkonflikt, eller skyldes ulikheten situasjon, strategi eller undertekst?"});
  }
  const next=declarations.slice(i+1).find(c=>c.role===a.role&&c.target===a.target);
  if(next&&next.polarity!==a.polarity)changes.push({kind:"changed-statement",role:a.role,certainty:"possible",target:a.target,evidence:[a.evidence,next.evidence],question:"Hva har endret karakterens uttalte standpunkt?"});
 }
 const exchanges=[];
 for(let i=0;i<review.beats.length-1;i++){
  const a=review.beats[i],c=review.beats[i+1];
  if(a.kind!=="question"||a.role===c.role||c.kind!=="explicit-refusal")continue;
  exchanges.push({kind:"question-followed-by-refusal",certainty:"possible",evidence:[a.evidence,c.evidence],alternatives:[{direction:"guarded",interpretation:"Holder informasjon tilbake."},{direction:"uneasy",interpretation:"Vegrer seg for å svare."}],question:"Hvilken tolkning passer karakterens motivasjon? Begge må vurderes, ikke antas."});
 }
 return {status:"review",readOnly:true,method:"literal-character-statements",roles,tensions,changes,exchanges,limitations:["Uttalte ønsker kan være løgn, strategi eller ironi.","Sammenfallende ord beviser ikke felles mål; språklige varianter kan overses.","Relasjoner og undertekst må vurderes av regissøren.","Ingen spillestil endres av analysen."]};
}

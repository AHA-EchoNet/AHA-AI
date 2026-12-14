// Read-only pedagogical layer; never rates audio quality or mastery.
export function createMusicAcademy({studio,profiles,authorize}){
 if(typeof studio?.stepsFor!=='function'||typeof studio?.synth!=='function'||typeof studio?.effects!=='function'||typeof profiles?.get!=='function'||typeof authorize!=='function')throw Error('invalid academy dependencies');
 const lessons=[
 {id:'pulse',title:'Puls og tempo',area:'Rytme',explanation:'BPM angir antall fjerdedelsslag per minutt. Fire slag gir én 4/4-takt.',task:'Sett tempoet til 120 BPM og lytt til pulsen.',command:'Sett tempoet til 120 BPM'},
 {id:'four-floor',title:'Fire slag på gulvet',area:'Rytme',explanation:'Basstromme på hvert fjerdedelsslag gir en jevn dansepuls.',task:'Plasser basstrommen på trinn 1, 5, 9 og 13 i første takt.',command:'Sett basstrommen på trinn 1, 5, 9, 13'},
 {id:'swing',title:'Swing',area:'Rytme',explanation:'Swing forskyver annenhver underdeling uten å endre taktens samlede varighet.',task:'Prøv en swingverdi mellom 15 og 30 prosent.',command:'Sett swing til 20 %'},
 {id:'triad',title:'Durtreklang',area:'Harmoni',explanation:'En durtreklang består av grunntone, stor ters og ren kvint.',task:'Lag en C-dur-akkord på et melodispor.',command:'Lag akkordprogresjon i C dur'},
 {id:'minor',title:'Molltreklang',area:'Harmoni',explanation:'En molltreklang har liten ters og ren kvint.',task:'Lag en A-moll-akkord på et melodispor.',command:'Lag akkordprogresjon i A moll'},
 {id:'bassline',title:'Bass og harmonisk fundament',area:'Harmoni',explanation:'Basslinjen kan støtte harmonien med grunntoner og andre akkordtoner.',task:'Lag minst fire bassnoter.',command:'Lag basslinje i A moll'},
 {id:'balance',title:'Nivåbalanse',area:'Miks',explanation:'Sporvolum er et relativt nivå. En lavere innstilling betyr ikke nødvendigvis mindre opplevd lydstyrke i hele miksen.',task:'Sett basstrommens nivå til -15 dB.',command:null},
 {id:'space',title:'Romklang',area:'Miks',explanation:'Romklang tilfører en etterklangshale som kan gi inntrykk av rom.',task:'Sett romklang på skarptrommen til 20 prosent.',command:'Sett romklang på skarptrommen til 20 %'},
 {id:'filter',title:'Lavpassfilter',area:'Lyddesign',explanation:'Et lavpassfilter demper frekvenser over filterets overgangsområde.',task:'Sett bassens filter til høyst 600 Hz.',command:'Sett filter på bassen til 600 Hz'},
 {id:'release',title:'Lydens avslutning',area:'Lyddesign',explanation:'Release bestemmer hvor lenge tonen klinger etter at noten er avsluttet.',task:'Sett release på et melodispor til minst 400 ms.',command:'Sett release på bassen til 400 ms'},
 {id:'fill',title:'Rytmisk overgang',area:'Arrangement',explanation:'Et fill kan markere en overgang ved å variere rytmen i én takt.',task:'Lag en trommevariasjon i en senere takt.',command:'Lag trommefill på skarptrommen i takt 2'},
 {id:'sections',title:'Musikkens form',area:'Arrangement',explanation:'Seksjoner organiserer prosjektet. En markør alene endrer ikke lyden.',task:'Bruk minst to forskjellige seksjonsmarkører.',command:'Merk takt 2 som refreng'}
 ];
 const copy=x=>JSON.parse(JSON.stringify(x));
 function guard(actor,project){if(typeof actor!=='string'||!actor||typeof project!=='string'||!project||authorize(actor,'academy:read',{world:'music',project})!==true)throw Error('forbidden');}
 function validate(state){studio.actions['music:studio'](state,{type:'tempo',bpm:state.bpm});}
 function chordAt(state,root,third){
  for(const t of state.tracks){const groups=new Map();for(const n of t.notes??[]){const a=groups.get(n.step)??new Set();a.add(n.pitch%12);groups.set(n.step,a);}
   for(const a of groups.values())if(a.size===3&&[root,(root+third)%12,(root+7)%12].every(p=>a.has(p)))return true;
  }return false;
 }
 function inspect(id,state){
  const kick=state.tracks.find(t=>t.instrument==='kick'),snare=state.tracks.find(t=>t.instrument==='snare'),bass=state.tracks.find(t=>t.instrument==='bass');
  const melodic=state.tracks.filter(t=>['bass','pad','lead','keys'].includes(t.instrument));
  switch(id){
   case 'pulse':return [state.bpm===120,`${state.bpm} BPM`];
   case 'four-floor':{const a=kick?studio.stepsFor(kick,1):[];return [a.length===16&&a.every((v,i)=>v===Number(i%4===0)),kick?'Aktive trinn: '+a.flatMap((v,i)=>v?[i+1]:[]).join(', '):'Ingen basstromme'];}
   case 'swing':return [state.swing>=15&&state.swing<=30,`${state.swing} % swing`];
   case 'triad':return [chordAt(state,0,4),chordAt(state,0,4)?'C, E og G starter samtidig på ett spor.':'Fant ingen samtidig C-dur-treklang.'];
   case 'minor':return [chordAt(state,9,3),chordAt(state,9,3)?'A, C og E starter samtidig på ett spor.':'Fant ingen samtidig A-moll-treklang.'];
   case 'bassline':return [(bass?.notes?.length??0)>=4,`${bass?.notes?.length??0} bassnoter`];
   case 'balance':return [kick?.gainDb===-15,kick?`${kick.gainDb} dB`:'Ingen basstromme'];
   case 'space':return [!!snare&&studio.effects(snare).reverb===20,snare?`${studio.effects(snare).reverb} % romklang`:'Ingen skarptromme'];
   case 'filter':return [!!bass&&studio.synth(bass).cutoff<=600,bass?`${studio.synth(bass).cutoff} Hz`:'Ingen bass'];
   case 'release':return [melodic.some(t=>studio.synth(t).release>=400),melodic.map(t=>`${t.id}: ${studio.synth(t).release} ms`).join(', ')||'Ingen melodispor'];
   case 'fill':{const v=state.tracks.flatMap(t=>Object.entries(t.variations??{}).filter(([k,a])=>Number(k)>1&&JSON.stringify(a)!==JSON.stringify(t.steps)).map(([k])=>`${t.id}, takt ${k}`));return [v.length>0,v.join(', ')||'Ingen rytmevariasjon etter første takt'];}
   case 'sections':return [new Set(state.sections??[]).size>=2,(state.sections??[]).join(', ')||'Ingen seksjonsmarkører'];
   default:throw Error('unknown lesson');
  }
 }
 function catalog(){return copy(lessons);}
 function evaluate({actor,project,state,lessonId}){
  guard(actor,project);validate(state);
  const l=lessons.find(l=>l.id===lessonId);if(!l)throw Error('unknown lesson');
  const [met,evidence]=inspect(l.id,state);
  const profile=profiles.get({actor,owner:actor,world:'music'});
  const level=profile.enabled===true?profile.level:'beginner';
  const guidance=level==='advanced'?'Sammenlign lyd før og etter, og vurder om parameteren faktisk støtter det musikalske uttrykket.':level==='intermediate'?'Endre én parameter om gangen og sammenlign resultatet.':'Lytt til prosjektet før og etter endringen.';
  return {lessonId:l.id,criterionMet:met,evidence,explanation:l.explanation,guidance,task:l.task,command:l.command,limitation:'Kontrollen leser prosjektverdier, ikke lydkvalitet eller faktisk mestring.'};
 }
 function recordPractice(req){
  const result=evaluate(req);
  const p=profiles.get({actor:req.actor,owner:req.actor,world:'music'});
  if(p.enabled!==true)return {...result,recorded:false};
  if(!result.criterionMet)return {...result,recorded:false};
  const next=profiles.recordPractice({actor:req.actor,owner:req.actor,world:'music'});
  return {...result,recorded:true,practiceCount:next.practiceCount};
 }
 return {catalog,evaluate,recordPractice};
}

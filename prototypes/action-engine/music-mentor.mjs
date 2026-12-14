// RC28 read-only production guidance. No inferred mastery or automatic changes.
export function createMusicMentor({studio,profiles,authorize}){
 if(typeof studio?.propose!=='function'||typeof profiles?.get!=='function'||typeof authorize!=='function')throw Error('missing mentor dependencies');
 const goals=[
  {id:'song',label:'Bygg en hel låt'},
  {id:'mix',label:'Forbedre miksen'},
  {id:'learn',label:'Lær produksjonsteknikk'}
 ];
 function advise({actor,world,project,state,revision,goal='song'}){
  if(world!=='music'||typeof actor!=='string'||!actor||typeof project!=='string'||!project||authorize(actor,'assistant:read',{world,project})!==true)throw Error('forbidden');
  if(!Number.isSafeInteger(revision)||revision<0||!goals.some(g=>g.id===goal))throw Error('invalid mentor request');
  studio.actions['music:studio'](state,{type:'tempo',bpm:state.bpm});
  const profile=profiles.get({actor,owner:actor,world:'music'}),level=profile.enabled===true?profile.level:'beginner';
  const audible=studio.audibleTracks(state),bars=state.bars??1,drums=audible.filter(t=>['kick','snare','hat','perc'].includes(t.instrument)),notes=t=>t.notes??[];
  const has=i=>audible.some(t=>t.instrument===i&&notes(t).length);
  const hits=drums.reduce((sum,t)=>sum+Array.from({length:bars},(_,i)=>studio.stepsFor(t,i+1).filter(Boolean).length).reduce((a,b)=>a+b,0),0);
  const stages=[{id:'rhythm',label:'Rytmisk fundament',present:hits>0},{id:'harmony',label:'Harmoni',present:has('pad')},{id:'bass',label:'Basslinje',present:has('bass')},{id:'melody',label:'Melodi',present:has('lead')||has('keys')},{id:'form',label:'Arrangement',present:bars>=8&&new Set(state.sections??[]).size>=2},{id:'transition',label:'Overganger',present:(state.transitions??[]).length>0}];
  const result={goal,revision,level,personalized:profile.enabled===true,stages,project:{bars,bpm:state.bpm,audibleTracks:audible.length,drumHits:hits,notes:audible.reduce((n,t)=>n+notes(t).length,0)},next:null,limitation:'Veiledningen bygger på prosjektdata og valgte preferanser, ikke en vurdering av musikalsk kvalitet eller personlig mestring. Ingen endring utføres automatisk.'};
  function offer(id,title,evidence,command,lesson,detail){
   const p=command?studio.propose({text:command,snapshot:{state,revision}}):null;
   result.next={id,title,evidence,command:p?.status==='proposal'&&p.expectedRevision===revision?command:null,lesson,detail:level==='advanced'?detail:level==='intermediate'?'Sammenlign før og etter, og vurder om endringen passer låten.':'Lytt før og etter. Behold bare det du liker.'};
   if(command&&!result.next.command)result.next.note='Forslaget passer ikke direkte til dette prosjektet. Bruk verkstedet for å velge et egnet område.';
  }
  if(state.tracks.some(t=>t.solo===true)){offer('solo','Avslutt isolert lytting','Solo er aktivert.',null,null,'Helhetsvurdering krever at de relevante sporene er hørbare.');return result;}
  if(goal==='mix'){
   offer('measure','Mål lyden før du justerer',`${audible.length} hørbare spor.`,null,'balance','Bruk signalanalyse og isolert sporrapport; sample peak, RMS og spektral overlapp er målinger, ikke fasit.');return result;
  }
  if(!hits){offer('rhythm','Etabler en puls','Ingen hørbare trommeslag.',null,'four-floor','Velg et rytmespor og vurder dets rolle før du legger til nye elementer.');return result;}
  if(goal==='learn'){
   if(!has('bass'))offer('bass','Øv på bassens rolle','Ingen hørbar basslinje.',null,'bassline','Undersøk samspillet mellom grunntoner, akkorder og rytmiske aksenter.');
   else offer('filter','Utforsk klangforming','Basslinjen inneholder noter.',null,'filter','Sammenlign filterfrekvens og resonans med et konstant nivå; unngå å forveksle nivå med klang.');
   return result;
  }
  if(bars<8){offer('length','Gi ideen plass',`Prosjektet har ${bars} takter.`,'Sett arrangementet til 8 takter','sections','Utvid uten å slette eksisterende materiale; fyll nye områder kontrollert.');return result;}
  if(!has('pad')){offer('harmony','Velg et harmonisk fundament','Ingen hørbar pad med noter.',null,'triad','Velg toneart og progresjon i komposisjonsverkstedet. Ikke anta C-dur eller overskriv eksisterende harmonikk.');return result;}
  if(!has('bass')){offer('bass','Legg til harmonisk fundament','Akkordspor finnes, men ingen hørbar basslinje.',null,'bassline','Velg toneart som passer eksisterende harmonikk; prøv en basslinje og lytt mot akkordene.');return result;}
  if(!has('lead')&&!has('keys')){offer('melody','Utvikle en melodisk idé','Harmoni og bass er tilgjengelige.',null,'minor','Velg et tomt område og passende toneart i komposisjonsverkstedet.');return result;}
  if(!stages.find(s=>s.id==='form').present){offer('form','Form arrangementet','Minst åtte takter, men få seksjonsmarkører.','Form arrangementet som rolig utvikling','sections','Forslaget endrer trommerytmer og anslagsstyrke; vurder dramaturgien før godkjenning.');return result;}
  if(!stages.find(s=>s.id==='transition').present){offer('transition','Prøv musikalske overganger','Arrangementet har flere seksjoner.','Lag diskret overgangsplan','fill','Vurder om overganger understreker form uten å dekke hovedmotivet.');return result;}
  offer('finish','Lytt, mål og revider','Alle seks prosjektindikatorer er til stede.',null,'balance','Kontroller lydsignal, dynamikk, overslag og mono. Eksporter en referanse; ingen indikator dokumenterer ferdig kvalitet.');
  return result;
 }
 return {advise,goals:()=>goals.map(g=>({...g}))};
}

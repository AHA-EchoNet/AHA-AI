// Metadata-only project analysis; host must supply authorized project snapshots and genuine script review.
export function createFilmAnalysis({read,authorize,copy,scriptReview}){
 if([read,authorize,copy,scriptReview].some(f=>typeof f!=='function'))throw Error('missing analysis dependencies');
 const areas=['script','director','camera','lighting','editing','sound','post'];
 const between=(v,lo,hi)=>typeof v==='number'&&Number.isFinite(v)&&v>=lo&&v<=hi;
 const isId=v=>typeof v==='string'&&v.length>0;
 function analyze({actor,project,revision}){
  if(!isId(actor)||!isId(project)||!Number.isSafeInteger(revision)||revision<0)throw Error('invalid context');
  const context={world:'film',project};
  if(authorize(actor,'film:workspace',context)!==true||authorize(actor,'film:analysis:read',context)!==true)throw Error('forbidden');
  const s=copy(read(context));if(s?.revision!==revision||!s.state)throw Error('stale context');
  const state=s.state,findings=[],coverage={};
  function add(area,code,kind,message,evidence,question,command){
   findings.push({area,code,kind,message,evidence:copy(evidence),...(question?{question}:{}),...(command?{suggestedInstruction:command}:{})});
  }
  function area(key,available,fn){
   if(authorize(actor,'film:analysis:'+key,context)!==true){coverage[key]='restricted';return;}
   if(!available){coverage[key]='missing';return;}
   coverage[key]='reviewed';
   try{fn();}catch(e){coverage[key]='incomplete';add(key,'incomplete-data','missing','Kontrollen kunne ikke fullføres med tilgjengelige data.',{});}
  }
  const lines=Array.isArray(state.scene?.lines)?state.scene.lines:null;
  area('script',!!state.script&&Array.isArray(state.scenes),()=>{
   const review=scriptReview(copy(state));if(review?.readOnly!==true||!Array.isArray(review.questions))throw Error('invalid script review');
   for(const q of review.questions)for(const question of q.questions||[])add('script','dramaturgy-question','creative','Dramaturgisk refleksjon',{sceneId:q.sceneId,title:q.title,purpose:q.purpose},question);
  });
  area('director',!!lines,()=>{
   if(!lines.length){add('director','no-shots','missing','Ingen klipp registrert.',{});return;}
   for(const [i,l] of lines.entries()){
    if(!['A','B'].includes(l.role))add('director','unknown-role','technical','Ugyldig skuespillerrolle.',{index:i,role:l.role});
    if(!between(l.duration,2,10))add('director','shot-duration','technical','Klippvarigheten er utenfor filmmotorens intervall.',{index:i,duration:l.duration});
    if(['walk','run','wave'].includes(l.motion)&&[l.gestureA,l.gestureB].some(g=>g&&g!=='none'))add('director','gesture-motion','creative','Samtidig bevegelse og gest kan begrense armgesten.',{index:i,motion:l.motion,gestureA:l.gestureA,gestureB:l.gestureB},'Kontroller kroppsspråket i avspilling.');
   }
  });
  area('camera',!!lines,()=>{
   for(const [i,l] of lines.entries()){
    const c=l.cameraSetup;
    if(!c){add('camera','missing-setup','missing','Kamerainnstillinger mangler.',{index:i});continue;}
    if(!['wide','A','B'].includes(l.camera)||![24,28,35,50,70,85].includes(c.lens)||!between(c.distance,.8,5.5)||!['follow','locked','pan','push','pull','truck','arc','manual'].includes(c.mode))add('camera','invalid-camera','technical','Kameraet har en verdi utenfor gjeldende kamerakontrakt.',{index:i,camera:l.camera,lens:c.lens,distance:c.distance,mode:c.mode});
   }
   if(lines.length>=3&&lines.every(l=>l.camera===lines[0].camera&&l.cameraSetup?.lens===lines[0].cameraSetup?.lens)&&lines[0].cameraSetup)add('camera','repeated-framing','creative','Samme motivvalg og objektiv gjennom minst tre klipp.',{count:lines.length,camera:lines[0].camera,lens:lines[0].cameraSetup.lens},'Er kontinuiteten tilsiktet, eller vil et reaksjonsbilde tilføre noe?');
  });
  area('lighting',!!lines,()=>{
   for(const [i,l] of lines.entries()){
    const c=l.cameraSetup;if(!c){add('lighting','missing-light','missing','Lysinnstillinger mangler.',{index:i});continue;}
    for(const [k,lo,hi] of [['exposure',-1,1],['keyPower',.1,1],['fillPower',0,1],['bounce',0,1],['softness',0,1]])if(!between(c[k],lo,hi))add('lighting','invalid-light','technical','Lysverdi utenfor motorens intervall.',{index:i,field:k,value:c[k]});
    const p=lines[i-1]?.cameraSetup;
    if(p&&between(p.exposure,-1,1)&&between(c.exposure,-1,1)&&Math.abs(c.exposure-p.exposure)>=.75)add('lighting','exposure-jump','creative','Stor endring i registrert eksponering mellom klipp.',{from:i-1,to:i,before:p.exposure,after:c.exposure},'Er lysskiftet motivert av fortellingen?');
   }
  });
  area('editing',Array.isArray(state.clips),()=>{
   const clips=state.clips;if(!clips.length){add('editing','empty-timeline','missing','Tidslinjen har ingen klipp.',{});return;}
   const seen=new Set();let total=0,valid=true;
   if(clips.length>6)add('editing','clip-limit','technical','Tidslinjen overstiger pilotens seks klipp.',{count:clips.length});
   for(const c of clips){
    if(!isId(c.id)||seen.has(c.id)||!isId(c.source)||!between(c.start,0,480)||!between(c.end,0,480)||c.end-c.start<.5){valid=false;add('editing','invalid-clip','technical','Ugyldig klipp eller duplisert klipp-ID.',{id:c.id,start:c.start,end:c.end});}else total+=c.end-c.start;
    seen.add(c.id);
    const sources=Array.isArray(state.sources)?state.sources.filter(x=>x.id===c.source):[];
    if(sources.length!==1||!between(sources[0].duration,.5,480))add('editing','source-unverified','missing','Kildevarigheten er ikke bekreftet.',{id:c.id,source:c.source});
    else if(c.end>sources[0].duration)add('editing','source-overrun','technical','Klippet går forbi kildeopptakets slutt.',{id:c.id,end:c.end,sourceDuration:sources[0].duration});
   }
   if(valid&&Number.isFinite(state.duration)&&Math.abs(state.duration-total)>1e-6)add('editing','duration-mismatch','technical','Registrert filmvarighet avviker fra tidslinjen.',{registered:state.duration,calculated:total});
   if(!state.timing||state.timing.status!=='verified-clear'||state.timing.recordedDialogue!==false||state.timing.externalAudio!==false||state.timing.absoluteCues!==false)add('editing','timing-review','missing','Lydsynkronisering må kontrolleres før automatisk trimming.',{timingStatus:state.timing?.status??null});
   if(valid&&clips.length>=3&&clips.every(c=>Math.abs((c.end-c.start)-(clips[0].end-clips[0].start))<1e-6))add('editing','equal-length','creative','Alle klipp har samme registrerte varighet.',{count:clips.length,seconds:clips[0].end-clips[0].start},'Passer den jevne rytmen til filmens hensikt?');
  });
  area('sound',!!state.mix,()=>{
   const m=state.mix;let active=0;
   for(const k of ['room','pulse','effect']){
    const t=m[k];if(!t||!between(t.level,0,1)||typeof t.mute!=='boolean'){add('sound','invalid-track','technical','Ugyldige miksinnstillinger.',{track:k});continue;}
    if(!t.mute&&t.level>0)active++;
   }
   if(!between(m.master,0,1))add('sound','invalid-master','technical','Ugyldig hovednivå.',{master:m.master});
   else if(m.master===0)add('sound','silent-master','creative','Hovednivået er null.',{master:m.master},'Er stillheten i bakgrunnsmiksen tilsiktet?');
   if(m.effect?.mute===false&&Number.isFinite(state.duration)&&(!between(m.cue,0,480)||m.cue>=state.duration))add('sound','cue-outside','technical','Aktiv effekt er plassert utenfor filmens tidslinje.',{cue:m.cue,duration:state.duration});
   if(active>=2&&['A','B'].some(k=>state.recordings?.[k]?.available===true))add('sound','dialogue-balance','creative','Flere bakgrunnsspor er aktive samtidig med tilgjengelig dialogopptak.',{activeBackgroundTracks:active},'Kontroller taletydelighet ved lytting; innstillingsverdier alene måler ikke lydstyrke.','gi dialogen mer plass');
  });
  area('post',!!state.plan,()=>{
   if(state.plan.projectId!==project)add('post','project-mismatch','technical','Postproduksjonsplanen tilhører et annet prosjekt.',{});
   else if(state.plan.status==='locked')add('post','locked-plan','observation','Postproduksjonsplanen er låst.',{status:'locked'});
  });
  return {project,revision,readOnly:true,coverage,findings,summary:{technical:findings.filter(x=>x.kind==='technical').length,creative:findings.filter(x=>x.kind==='creative').length,missing:findings.filter(x=>x.kind==='missing').length,reviewed:areas.filter(k=>coverage[k]==='reviewed').length},limitations:['Kun registrerte prosjektdata, ikke bilde- eller lydanalyse.','Kreative spørsmål er ikke kvalitetsdommer.','Ingen endringer, automatisk scoring eller forslag utføres.']};
 }
 return {analyze};
}

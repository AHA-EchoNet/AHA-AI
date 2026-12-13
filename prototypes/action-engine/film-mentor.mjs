// Host injects FilmWork catalogs. No historical verification, fabricated quotations or auto-application.
export function createFilmMentor({catalog,authorize,copy}){
 if(typeof authorize!=='function'||typeof copy!=='function')throw Error('missing dependencies');
 const tables={lessons:'mentor_lessons.json',mentors:'mentors.json',knowledge:'knowledge_entries.json',techniques:'techniques.json',films:'films.json'};
 const data={};
 for(const [key,file] of Object.entries(tables)){
  if(!Array.isArray(catalog?.[key]))throw Error('missing catalog '+key);
  const rows=copy(catalog[key]);const map=new Map();
  for(const row of rows){if(typeof row?.id!=='string'||!row.id||map.has(row.id))throw Error('invalid catalog '+key);map.set(row.id,row);}
  data[key]=map;
 }
 const aliases={
 'scenen mangler spenning':'scene_lacks_tension','spenningen forsvinner når jeg klipper':'cutting_breaks_intensity','midten av filmen går for sakte':'middle_feels_slow','jeg må vise at tiden går':'time_must_pass','karakteren virker flat':'character_feels_flat','følelsene kommer ikke frem':'emotion_is_hidden','bildet virker kunstig':'image_feels_artificial','for mye forklaring':'exposition_is_heavy','voiceover gjentar bildet':'voiceover_feels_redundant','scenen føles for liten':'scene_feels_small','stedet virker generisk':'location_feels_generic','kulissene virker usammenhengende':'sets_feel_inconsistent','filmmusikken virker generisk':'score_feels_generic','musikken overdriver følelsene':'emotion_is_overstated','traileren mangler et tydelig anslag':'trailer_has_no_hook','produksjonen er for omfattende':'production_scope_is_unfocused'};
 const labels={directing:'Regi',editing:'Klipp',acting:'Skuespillerkunst',cinematography:'Foto',screenwriting:'Manus',sound:'Lyd',locations:'Location',producing:'Produksjon',marketing:'Lansering',production_design:'Scenografi',music:'Filmmusikk'};
 function ref(key,id){return {file:'data/film/'+tables[key],id,repository:'Paradispartiet/HG_Film_Producer'};}
 function guard(actor,project){if(typeof actor!=='string'||!actor||typeof project!=='string'||!project||authorize(actor,'film:mentor:read',{world:'film',project})!==true)throw Error('forbidden');}
 function lessonView(l){
  const mentor=data.mentors.get(l.mentorId),tech=data.techniques.get(l.techniqueId),knowledge=data.knowledge.get(l.knowledgeEntryId),film=data.films.get(knowledge?.relatedHistoricalFilmId);
  return {lessonId:l.id,title:l.title,area:labels[l.focusArea]||l.focusArea,advice:l.advice,principle:l.examplePrinciple,experiment:l.suggestedAction,attribution:mentor?{name:mentor.name,kind:'catalog-mentor-not-direct-quotation',reference:ref('mentors',mentor.id)}:null,technique:tech?{name:tech.name,summary:tech.summary,reference:ref('techniques',tech.id)}:null,knowledge:knowledge?{title:knowledge.title,explanation:knowledge.explanation,reference:ref('knowledge',knowledge.id)}:null,filmExample:film?{title:film.title,year:film.year,director:film.director,reference:ref('films',film.id),evidenceStatus:'mapped'}:null,evidenceStatus:'mapped',reference:ref('lessons',l.id),unresolvedReferences:[['mentors',l.mentorId,mentor],['techniques',l.techniqueId,tech],['knowledge',l.knowledgeEntryId,knowledge],['films',knowledge?.relatedHistoricalFilmId,film]].filter(([,id,row])=>id!=null&&!row).map(([key,id])=>ref(key,id)),reflection:'Sammenlign forslaget med originalen. Hvilken virkning passer best til din hensikt?'};
 }
 function advise({actor,project,text,problemTags,limit=3}){
  guard(actor,project);
  if(!Number.isInteger(limit)||limit<1||limit>5)throw Error('invalid limit');
  if(text!==undefined&&(typeof text!=='string'||text.length>250))return {status:'clarify',readOnly:true,lessons:[]};
  if(problemTags!==undefined&&(!Array.isArray(problemTags)||problemTags.length>8||problemTags.some(t=>typeof t!=='string'||t.length>100)))throw Error('invalid tags');
  const normalized=typeof text==='string'?text.normalize('NFC').toLocaleLowerCase('nb-NO').trim().replace(/\s+/gu,' ').replace(/[.!?]$/u,''):'';
  const tag=Object.hasOwn(aliases,normalized)?aliases[normalized]:null;
  const tags=new Set([...(problemTags||[]),...(tag?[tag]:[])]);
  if(!tags.size)return {status:'clarify',readOnly:true,lessons:[]};
  const ranked=[...data.lessons.values()].map((l,index)=>({l,index,count:[...new Set(l.problemTags||[])].filter(t=>tags.has(t)).length})).filter(x=>x.count).sort((a,b)=>b.count-a.count||a.index-b.index);
  return {status:ranked.length?'ok':'no-match',readOnly:true,lessons:ranked.slice(0,limit).map(x=>lessonView(x.l)),note:'Faglige forslag fra FilmWork-katalogen, ikke direkte sitater, dokumenterte filmhistoriske påstander eller automatiske endringer.'};
 }
 function technique({actor,project,id}){
  guard(actor,project);const t=data.techniques.get(id);
  if(!t)return {status:'no-match',readOnly:true};
  const k=data.knowledge.get(t.knowledgeEntryId),film=data.films.get(k?.relatedHistoricalFilmId);
  return {status:'ok',readOnly:true,evidenceStatus:'mapped',name:t.name,summary:t.summary,problem:t.solves,reference:ref('techniques',id),knowledge:k?{title:k.title,explanation:k.explanation,reference:ref('knowledge',k.id)}:null,filmExample:film?{title:film.title,year:film.year,reference:ref('films',film.id),evidenceStatus:'mapped'}:null};
 }
 return {advise,technique};
}

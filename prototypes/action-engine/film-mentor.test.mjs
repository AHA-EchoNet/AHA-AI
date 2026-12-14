import test from 'node:test';
import assert from 'node:assert/strict';
import {createFilmMentor} from './film-mentor.mjs';
// Minimal fixture based on actual FilmWork catalog IDs and links.
const catalog={
  "lessons": [
    {
      "id": "mentor_lesson_suspense_audience_information",
      "mentorId": "mentor_002",
      "focusArea": "directing",
      "problemTags": [
        "scene_lacks_tension",
        "suspense_is_flat",
        "audience_knows_too_little"
      ],
      "techniqueId": "technique_cross_cutting",
      "knowledgeEntryId": "knowledge_cross_cutting",
      "title": "Let the audience see the danger"
    },
    {
      "id": "mentor_lesson_montage_compress_progress",
      "mentorId": "mentor_001",
      "focusArea": "editing",
      "problemTags": [
        "middle_feels_slow",
        "progress_is_repetitive",
        "time_must_pass"
      ],
      "techniqueId": "technique_montage",
      "knowledgeEntryId": "knowledge_montage",
      "title": "Compress progress through montage"
    },
    {
      "id": "mentor_lesson_close_up_reaction",
      "mentorId": "mentor_003",
      "focusArea": "acting",
      "problemTags": [
        "character_feels_flat",
        "emotion_is_hidden",
        "performance_lacks_focus"
      ],
      "techniqueId": "technique_close_up",
      "knowledgeEntryId": "knowledge_close_up",
      "title": "Make the reaction the event"
    },
    {
      "id": "mentor_lesson_natural_light_schedule",
      "mentorId": "mentor_005",
      "focusArea": "cinematography",
      "problemTags": [
        "lighting_budget_is_tight",
        "image_feels_artificial",
        "limited_lighting_package"
      ],
      "techniqueId": "technique_natural_light",
      "knowledgeEntryId": "knowledge_natural_light",
      "title": "Design the day around natural light"
    },
    {
      "id": "mentor_lesson_long_take_pressure",
      "mentorId": "mentor_002",
      "focusArea": "directing",
      "problemTags": [
        "cutting_breaks_intensity",
        "scene_needs_immediacy",
        "tension_dissipates"
      ],
      "techniqueId": "technique_long_take",
      "knowledgeEntryId": "knowledge_long_take",
      "title": "Sustain pressure in one take"
    },
    {
      "id": "mentor_lesson_voiceover_counterpoint",
      "mentorId": "mentor_003",
      "focusArea": "screenwriting",
      "problemTags": [
        "inner_life_is_unclear",
        "voiceover_feels_redundant",
        "exposition_is_heavy"
      ],
      "techniqueId": "technique_voiceover",
      "knowledgeEntryId": "knowledge_voiceover",
      "title": "Use voiceover as counterpoint"
    },
    {
      "id": "mentor_lesson_offscreen_sound_world",
      "mentorId": "mentor_006",
      "focusArea": "sound",
      "problemTags": [
        "scene_feels_small",
        "threat_is_too_visible",
        "budget_cannot_show_scale"
      ],
      "techniqueId": "technique_offscreen_sound",
      "knowledgeEntryId": "knowledge_offscreen_sound",
      "title": "Build the unseen world with sound"
    },
    {
      "id": "mentor_lesson_location_dramatic_function",
      "mentorId": "mentor_005",
      "focusArea": "locations",
      "problemTags": [
        "location_feels_generic",
        "setting_has_no_story_value",
        "visual_world_is_weak"
      ],
      "techniqueId": null,
      "knowledgeEntryId": null,
      "title": "Choose a location that tells the story"
    },
    {
      "id": "mentor_lesson_constraint_single_resource",
      "mentorId": "mentor_001",
      "focusArea": "producing",
      "problemTags": [
        "budget_is_too_low",
        "schedule_is_overloaded",
        "production_scope_is_unfocused"
      ],
      "techniqueId": null,
      "knowledgeEntryId": null,
      "title": "Turn the budget limit into a rule"
    },
    {
      "id": "mentor_lesson_trailer_positioning",
      "mentorId": "mentor_002",
      "focusArea": "marketing",
      "problemTags": [
        "trailer_has_no_hook",
        "audience_is_unclear",
        "campaign_feels_generic"
      ],
      "techniqueId": null,
      "knowledgeEntryId": null,
      "title": "Promise one clear audience experience"
    },
    {
      "id": "mentor_lesson_production_design_visual_rule",
      "mentorId": "mentor_005",
      "focusArea": "production_design",
      "problemTags": [
        "visual_world_is_weak",
        "sets_feel_inconsistent",
        "production_design_is_decorative"
      ],
      "techniqueId": null,
      "knowledgeEntryId": null,
      "title": "Give the visual world a governing rule"
    },
    {
      "id": "mentor_lesson_music_motif_development",
      "mentorId": "mentor_006",
      "focusArea": "music",
      "problemTags": [
        "score_feels_generic",
        "emotion_is_overstated",
        "character_arc_needs_cohesion"
      ],
      "techniqueId": null,
      "knowledgeEntryId": null,
      "title": "Let a motif change with the character"
    }
  ],
  "mentors": [
    {
      "id": "mentor_001",
      "name": "Sergei Eisenstein"
    },
    {
      "id": "mentor_002",
      "name": "Alfred Hitchcock"
    },
    {
      "id": "mentor_003",
      "name": "Ingmar Bergman"
    },
    {
      "id": "mentor_004",
      "name": "Jean-Luc Godard"
    },
    {
      "id": "mentor_005",
      "name": "Roger Deakins"
    },
    {
      "id": "mentor_006",
      "name": "Walter Murch"
    }
  ],
  "knowledge": [
    {
      "id": "knowledge_montage",
      "title": "Montage",
      "relatedHistoricalFilmId": "historical_film_battleship_potemkin"
    },
    {
      "id": "knowledge_close_up",
      "title": "Close-up",
      "relatedHistoricalFilmId": "historical_film_passion_of_joan_of_arc"
    },
    {
      "id": "knowledge_long_take",
      "title": "Long take",
      "relatedHistoricalFilmId": "historical_film_touch_of_evil"
    },
    {
      "id": "knowledge_jump_cut",
      "title": "Jump cut",
      "relatedHistoricalFilmId": "historical_film_breathless"
    },
    {
      "id": "knowledge_voiceover",
      "title": "Voiceover",
      "relatedHistoricalFilmId": "historical_film_double_indemnity"
    },
    {
      "id": "knowledge_natural_light",
      "title": "Natural light",
      "relatedHistoricalFilmId": "historical_film_days_of_heaven"
    },
    {
      "id": "knowledge_cross_cutting",
      "title": "Cross-cutting",
      "relatedHistoricalFilmId": "historical_film_intolerance"
    },
    {
      "id": "knowledge_match_cut",
      "title": "Match cut",
      "relatedHistoricalFilmId": "historical_film_2001_a_space_odyssey"
    },
    {
      "id": "knowledge_handheld_camera",
      "title": "Handheld camera",
      "relatedHistoricalFilmId": "historical_film_festen"
    },
    {
      "id": "knowledge_offscreen_sound",
      "title": "Offscreen sound",
      "relatedHistoricalFilmId": "historical_film_jaws"
    }
  ],
  "techniques": [
    {
      "id": "technique_montage",
      "name": "Montage",
      "knowledgeEntryId": "knowledge_montage"
    },
    {
      "id": "technique_close_up",
      "name": "Close-up",
      "knowledgeEntryId": "knowledge_close_up"
    },
    {
      "id": "technique_long_take",
      "name": "Long take",
      "knowledgeEntryId": "knowledge_long_take"
    },
    {
      "id": "technique_jump_cut",
      "name": "Jump cut",
      "knowledgeEntryId": "knowledge_jump_cut"
    },
    {
      "id": "technique_voiceover",
      "name": "Voiceover",
      "knowledgeEntryId": "knowledge_voiceover"
    },
    {
      "id": "technique_natural_light",
      "name": "Natural light",
      "knowledgeEntryId": "knowledge_natural_light"
    },
    {
      "id": "technique_cross_cutting",
      "name": "Cross-cutting",
      "knowledgeEntryId": "knowledge_cross_cutting"
    },
    {
      "id": "technique_match_cut",
      "name": "Match cut",
      "knowledgeEntryId": "knowledge_match_cut"
    },
    {
      "id": "technique_handheld_camera",
      "name": "Handheld camera",
      "knowledgeEntryId": "knowledge_handheld_camera"
    },
    {
      "id": "technique_offscreen_sound",
      "name": "Offscreen sound",
      "knowledgeEntryId": "knowledge_offscreen_sound"
    }
  ],
  "films": [
    {
      "id": "historical_film_battleship_potemkin",
      "title": "Battleship Potemkin",
      "year": 1925,
      "director": "Sergei Eisenstein"
    },
    {
      "id": "historical_film_passion_of_joan_of_arc",
      "title": "The Passion of Joan of Arc",
      "year": 1928,
      "director": "Carl Th. Dreyer"
    },
    {
      "id": "historical_film_touch_of_evil",
      "title": "Touch of Evil",
      "year": 1958,
      "director": "Orson Welles"
    },
    {
      "id": "historical_film_breathless",
      "title": "Breathless",
      "year": 1960,
      "director": "Jean-Luc Godard"
    },
    {
      "id": "historical_film_double_indemnity",
      "title": "Double Indemnity",
      "year": 1944,
      "director": "Billy Wilder"
    },
    {
      "id": "historical_film_days_of_heaven",
      "title": "Days of Heaven",
      "year": 1978,
      "director": "Terrence Malick"
    },
    {
      "id": "historical_film_intolerance",
      "title": "Intolerance",
      "year": 1916,
      "director": "D.W. Griffith"
    },
    {
      "id": "historical_film_2001_a_space_odyssey",
      "title": "2001: A Space Odyssey",
      "year": 1968,
      "director": "Stanley Kubrick"
    },
    {
      "id": "historical_film_festen",
      "title": "Festen",
      "year": 1998,
      "director": "Thomas Vinterberg"
    },
    {
      "id": "historical_film_jaws",
      "title": "Jaws",
      "year": 1975,
      "director": "Steven Spielberg"
    }
  ]
};
function checks(factory,catalog){
 const out=[];const test=(name,fn)=>{try{fn();out.push({name,pass:true});}catch(e){out.push({name,pass:false,error:String(e)});}};
 const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(`expected ${JSON.stringify(b)}, got ${JSON.stringify(a)}`);};
 const throws=(fn,msg)=>{try{fn();}catch(e){if(e.message===msg)return;throw e;}throw Error('expected '+msg);};
 const copy=x=>JSON.parse(JSON.stringify(x)),req={actor:'alice',project:'film-1'};
 const make=(c=catalog,allow=true)=>factory({catalog:c,authorize:()=>allow,copy});const a=make();
 const cases=[['scenen mangler spenning','mentor_lesson_suspense_audience_information'],['spenningen forsvinner når jeg klipper','mentor_lesson_long_take_pressure'],['midten av filmen går for sakte','mentor_lesson_montage_compress_progress'],['jeg må vise at tiden går','mentor_lesson_montage_compress_progress'],['karakteren virker flat','mentor_lesson_close_up_reaction'],['følelsene kommer ikke frem','mentor_lesson_close_up_reaction'],['bildet virker kunstig','mentor_lesson_natural_light_schedule'],['for mye forklaring','mentor_lesson_voiceover_counterpoint'],['voiceover gjentar bildet','mentor_lesson_voiceover_counterpoint'],['scenen føles for liten','mentor_lesson_offscreen_sound_world'],['stedet virker generisk','mentor_lesson_location_dramatic_function'],['kulissene virker usammenhengende','mentor_lesson_production_design_visual_rule'],['filmmusikken virker generisk','mentor_lesson_music_motif_development'],['musikken overdriver følelsene','mentor_lesson_music_motif_development'],['traileren mangler et tydelig anslag','mentor_lesson_trailer_positioning'],['produksjonen er for omfattende','mentor_lesson_constraint_single_resource']];
 for(const [text,id] of cases)test(text,()=>{const r=a.advise({...req,text});eq(r.status,'ok');eq(r.lessons[0].lessonId,id);});
 test('all 12 lessons independently reachable',()=>{for(const l of catalog.lessons)if(!a.advise({...req,problemTags:[l.problemTags[0]],limit:5}).lessons.some(x=>x.lessonId===l.id))throw Error(l.id);});
 test('all ten techniques independently reachable',()=>{for(const t of catalog.techniques)eq(a.technique({...req,id:t.id}).status,'ok');});
 test('authorization required',()=>throws(()=>make(catalog,false).advise({...req,text:cases[0][0]}),'forbidden'));
 test('technique authorization required',()=>throws(()=>make(catalog,false).technique({...req,id:catalog.techniques[0].id}),'forbidden'));
 test('unknown natural language clarified',()=>eq(a.advise({...req,text:'finn på et sitat'}).status,'clarify'));
 test('unknown problem tags not invented',()=>eq(a.advise({...req,problemTags:['invented']}).status,'no-match'));
 test('negation not treated as request',()=>eq(a.advise({...req,text:'scenen mangler ikke spenning'}).status,'clarify'));
 test('unknown technique not invented',()=>eq(a.technique({...req,id:'fake'}).status,'no-match'));
 test('rank by matched tags',()=>eq(a.advise({...req,problemTags:['scene_lacks_tension','middle_feels_slow','time_must_pass']}).lessons[0].lessonId,'mentor_lesson_montage_compress_progress'));
 test('result limit respected',()=>eq(a.advise({...req,problemTags:['scene_lacks_tension','middle_feels_slow'],limit:1}).lessons.length,1));
 test('duplicate tags not double counted',()=>eq(a.advise({...req,problemTags:['middle_feels_slow','scene_lacks_tension','middle_feels_slow']}).lessons[0].lessonId,'mentor_lesson_suspense_audience_information'));
 test('source provenance retained',()=>{const l=a.advise({...req,text:cases[2][0]}).lessons[0];eq(l.reference.file,'data/film/mentor_lessons.json');eq(l.knowledge.reference.id,'knowledge_montage');eq(l.filmExample.reference.id,'historical_film_battleship_potemkin');});
 test('no false verified status or direct quotation',()=>{const l=a.advise({...req,text:cases[2][0]}).lessons[0];eq(l.evidenceStatus,'mapped');eq(l.filmExample.evidenceStatus,'mapped');eq(l.attribution.kind,'catalog-mentor-not-direct-quotation');});
 test('no action or aesthetic grading',()=>{const r=a.advise({...req,text:cases[2][0]});eq(r.readOnly,true);eq(Object.hasOwn(r,'action'),false);eq(Object.hasOwn(r.lessons[0],'statChanges'),false);});
 test('missing film reference marked unresolved',()=>{const c=copy(catalog);c.films=[];const l=make(c).advise({...req,text:cases[2][0]}).lessons[0];eq(l.filmExample,null);eq(l.unresolvedReferences.some(x=>x.id==='historical_film_battleship_potemkin'),true);});
 test('optional technique not invented',()=>eq(a.advise({...req,text:'stedet virker generisk'}).lessons[0].technique,null));
 test('source objects not mutated',()=>{const before=copy(catalog);a.advise({...req,text:cases[0][0]});eq(catalog,before);});
 test('detached results',()=>{const r=a.advise({...req,text:cases[2][0]});r.lessons[0].filmExample.title='changed';eq(a.advise({...req,text:cases[2][0]}).lessons[0].filmExample.title,catalog.films.find(f=>f.id==='historical_film_battleship_potemkin').title);});
 test('invalid limit rejected',()=>throws(()=>a.advise({...req,text:cases[0][0],limit:999}),'invalid limit'));
 test('duplicate catalog entry rejected',()=>{const c=copy(catalog);c.lessons.push(c.lessons[0]);throws(()=>make(c),'invalid catalog lessons');});
 return out;
}
for(const c of checks(createFilmMentor,catalog))test(c.name,()=>assert.ok(c.pass,c.error));

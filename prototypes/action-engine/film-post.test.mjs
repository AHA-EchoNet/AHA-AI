import test from 'node:test';
import assert from 'node:assert/strict';
import {createFilmPostAdapter} from './film-post.mjs';
// Snapshot of actual public FilmWork catalog fields; host apply functions mocked.
const data={
  "editDecisions": [
    {
      "id": "edit_tighten_middle_act",
      "type": "edit",
      "description": "Remove repeated beats and enter scenes later to restore forward movement.",
      "title": "Tighten the middle act",
      "cost": 18000,
      "statChanges": {
        "pacing": 10,
        "structure": 5,
        "audienceAppeal": 3
      }
    },
    {
      "id": "edit_preserve_long_takes",
      "type": "edit",
      "description": "Let performance and blocking carry complete dramatic passages without coverage-driven cutting.",
      "title": "Preserve long takes",
      "cost": 12000,
      "statChanges": {
        "quality": 5,
        "emotion": 6,
        "criticalAppeal": 5
      }
    },
    {
      "id": "edit_montage_acceleration",
      "type": "edit",
      "description": "Compress process and elapsed time into a rhythmic progression of images.",
      "title": "Montage acceleration",
      "cost": 22000,
      "statChanges": {
        "pacing": 12,
        "audienceAppeal": 5,
        "quality": 2
      }
    },
    {
      "id": "edit_nonlinear_restructure",
      "type": "edit",
      "description": "Reorder story information so cause, memory, and consequence create a new dramatic pattern.",
      "title": "Nonlinear restructure",
      "cost": 34000,
      "statChanges": {
        "structure": 9,
        "criticalAppeal": 7,
        "identity": 5,
        "clarity": -7
      }
    },
    {
      "id": "edit_remove_exposition",
      "type": "edit",
      "description": "Cut dialogue and beats that explain information already carried by action or image.",
      "title": "Remove exposition",
      "cost": 10000,
      "statChanges": {
        "clarity": 3,
        "pacing": 8,
        "criticalAppeal": 4
      }
    },
    {
      "id": "edit_add_reaction_shots",
      "type": "edit",
      "description": "Use available coverage to hold on characters as information lands.",
      "title": "Add reaction shots",
      "cost": 9000,
      "statChanges": {
        "emotion": 10,
        "clarity": 4,
        "quality": 3
      }
    },
    {
      "id": "edit_crosscut_climax",
      "type": "edit",
      "description": "Interleave simultaneous actions to build convergence, urgency, and dramatic irony.",
      "title": "Crosscut the climax",
      "cost": 26000,
      "statChanges": {
        "pacing": 10,
        "structure": 8,
        "audienceAppeal": 6
      }
    },
    {
      "id": "edit_slow_cinema_patience",
      "type": "edit",
      "description": "Protect duration, silence, and observation so the viewer experiences time with the characters.",
      "title": "Slow cinema patience",
      "cost": 14000,
      "statChanges": {
        "quality": 6,
        "emotion": 5,
        "criticalAppeal": 9,
        "audienceAppeal": -5
      }
    }
  ],
  "soundDecisions": [
    {
      "id": "sound_offscreen_threat",
      "type": "sound",
      "description": "Place specific sounds beyond the frame to make unseen space dramatically active.",
      "title": "Emphasize offscreen threat",
      "cost": 21000,
      "statChanges": {
        "sound": 9,
        "immersion": 10,
        "emotion": 4
      }
    },
    {
      "id": "sound_dialogue_clarity",
      "type": "sound",
      "description": "Prioritize intelligibility through editorial repair, selective ADR, and restrained mixing.",
      "title": "Clean dialogue clarity",
      "cost": 28000,
      "statChanges": {
        "clarity": 12,
        "sound": 6,
        "quality": 3
      }
    },
    {
      "id": "sound_city_ambience",
      "type": "sound",
      "description": "Layer traffic, rooms, crowds, and distant activity into a location-specific urban bed.",
      "title": "Build city ambience",
      "cost": 24000,
      "statChanges": {
        "immersion": 11,
        "identity": 5,
        "sound": 6
      }
    },
    {
      "id": "sound_subjective_perspective",
      "type": "sound",
      "description": "Filter the mix through a character's stress, memory, or attention.",
      "title": "Subjective sound perspective",
      "cost": 26000,
      "statChanges": {
        "emotion": 7,
        "identity": 8,
        "sound": 6
      }
    },
    {
      "id": "sound_silence_tension",
      "type": "sound",
      "description": "Strip expected ambience before decisive moments so small sounds gain dramatic force.",
      "title": "Silence for tension",
      "cost": 9000,
      "statChanges": {
        "emotion": 8,
        "sound": 5,
        "criticalAppeal": 4
      }
    },
    {
      "id": "sound_practical_location",
      "type": "sound",
      "description": "Retain textured production sound and real acoustic imperfections where they support authenticity.",
      "title": "Practical location sound",
      "cost": 16000,
      "statChanges": {
        "immersion": 9,
        "quality": 4,
        "identity": 5
      }
    }
  ],
  "musicDecisions": [
    {
      "id": "music_recurring_motif",
      "type": "music",
      "description": "Repeat and transform a concise musical idea across key character and story turns.",
      "title": "Recurring motif",
      "cost": 32000,
      "statChanges": {
        "emotion": 8,
        "identity": 10,
        "quality": 3
      }
    },
    {
      "id": "music_minimal_score",
      "type": "music",
      "description": "Use sparse instrumentation and carefully rationed cues to preserve dramatic space.",
      "title": "Minimal score",
      "cost": 20000,
      "statChanges": {
        "criticalAppeal": 5,
        "emotion": 4,
        "identity": 6
      }
    },
    {
      "id": "music_emotional_theme",
      "type": "music",
      "description": "Write a lyrical theme that gives the central relationship an immediate emotional voice.",
      "title": "Emotional theme",
      "cost": 38000,
      "statChanges": {
        "emotion": 13,
        "audienceAppeal": 6,
        "quality": 3
      }
    },
    {
      "id": "music_rhythmic_pulse",
      "type": "music",
      "description": "Drive transitions and escalating sequences with a controlled rhythmic engine.",
      "title": "Rhythmic pulse",
      "cost": 30000,
      "statChanges": {
        "pacing": 9,
        "audienceAppeal": 6,
        "emotion": 4
      }
    },
    {
      "id": "music_period_texture",
      "type": "music",
      "description": "Use instrumentation and recording character associated with the story's era.",
      "title": "Period music texture",
      "cost": 42000,
      "statChanges": {
        "identity": 12,
        "immersion": 7,
        "criticalAppeal": 4
      }
    },
    {
      "id": "music_no_score_realism",
      "type": "music",
      "description": "Remove non-diegetic music and let performance, rooms, and practical sources carry emotion.",
      "title": "No-score realism",
      "cost": 6000,
      "statChanges": {
        "quality": 5,
        "criticalAppeal": 8,
        "immersion": 6,
        "audienceAppeal": -4
      }
    }
  ],
  "colorDecisions": [
    {
      "id": "color_naturalistic_grade",
      "type": "color",
      "description": "Balance skin tones and locations while retaining believable contrast and available-light character.",
      "title": "Naturalistic grade",
      "cost": 22000,
      "statChanges": {
        "visualStyle": 7,
        "quality": 6,
        "immersion": 4
      }
    },
    {
      "id": "color_high_contrast_noir",
      "type": "color",
      "description": "Deepen blacks, isolate highlights, and build graphic separation around faces and architecture.",
      "title": "High-contrast noir",
      "cost": 30000,
      "statChanges": {
        "visualStyle": 13,
        "mood": 10,
        "genreClarity": 7
      }
    },
    {
      "id": "color_warm_nostalgia",
      "type": "color",
      "description": "Shape highlights and production colors toward warmth while keeping memory from becoming sentimental haze.",
      "title": "Warm nostalgia",
      "cost": 26000,
      "statChanges": {
        "mood": 10,
        "emotion": 7,
        "visualStyle": 7
      }
    },
    {
      "id": "color_cold_urban_palette",
      "type": "color",
      "description": "Control warmth and emphasize steel, concrete, and winter light across city locations.",
      "title": "Cold urban palette",
      "cost": 27000,
      "statChanges": {
        "visualStyle": 10,
        "mood": 9,
        "identity": 6
      }
    },
    {
      "id": "color_desaturated_realism",
      "type": "color",
      "description": "Reduce color intensity selectively to foreground faces, weather, and material texture.",
      "title": "Desaturated realism",
      "cost": 24000,
      "statChanges": {
        "quality": 5,
        "visualStyle": 8,
        "criticalAppeal": 5
      }
    },
    {
      "id": "color_saturated_genre",
      "type": "color",
      "description": "Push controlled color contrast to make the film's genre identity immediate and memorable.",
      "title": "Saturated genre look",
      "cost": 32000,
      "statChanges": {
        "visualStyle": 12,
        "genreClarity": 10,
        "audienceAppeal": 5
      }
    }
  ]
};
function checks(factory,data){
 const out=[];const test=(name,fn)=>{try{fn();out.push({name,pass:true});}catch(e){out.push({name,pass:false,error:String(e)});}};
 const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error('Expected '+JSON.stringify(b)+', got '+JSON.stringify(a));};
 const throws=(fn,msg)=>{try{fn();}catch(e){if(e.message===msg)return;throw e;}throw Error('Expected '+msg);};
 const plan={id:'post_plan_demo',projectId:'demo',status:'planned',editDecisionIds:[],soundDecisionIds:[],musicDecisionIds:[],colorDecisionIds:[],notes:[]};
 const apply=Object.fromEntries(['edit','sound','music','color'].map(t=>[t,(p,d)=>({plan:{...p,[t+'DecisionIds']:[...p[t+'DecisionIds'],d.id]},decisionId:d.id,alreadyApplied:false})]));
 const make=(override={})=>factory({data,apply,...override});const request={plan,revision:7};
 test('26 actual catalog decisions',()=>eq(make().decisionIds().length,26));
 const cases=[['behold lange tagninger','edit_preserve_long_takes'],['stram opp andre akt','edit_tighten_middle_act'],['bruk montasje','edit_montage_acceleration'],['gjør dialogen tydeligere','sound_dialogue_clarity'],['bruk stillhet for spenning','sound_silence_tension'],['bruk mindre filmmusikk','music_minimal_score'],['bruk tilbakevendende musikalsk motiv','music_recurring_motif'],['bruk naturlige farger','color_naturalistic_grade'],['gi filmen et kaldere urbant uttrykk','color_cold_urban_palette'],['bruk noir-kontrast','color_high_contrast_noir']];
 for(const [text,id] of cases)test('phrase: '+text,()=>{const p=make().propose({...request,text});eq(p.args.decisionId,id);eq(p.expectedRevision,7);});
 for(const type of ['edit','sound','music','color'])test('dispatch '+type+' to host function',()=>{const d=data[type+'Decisions'][0];const a=make().actions['film:post-decision'];const result=a({plan},{decisionId:d.id});eq(result.state.plan[type+'DecisionIds'],[d.id]);eq(plan[type+'DecisionIds'],[]);});
 test('unsupported creative request clarified',()=>eq(make().propose({...request,text:'endre kameraet'}).status,'clarify'));
 test('negated command clarified',()=>eq(make().propose({...request,text:'ikke bruk montasje'}).status,'clarify'));
 test('compound command clarified',()=>eq(make().propose({...request,text:'bruk montasje og slett filmen'}).status,'clarify'));
 test('locked plan rejects proposal',()=>eq(make().propose({...request,plan:{...plan,status:'locked'},text:'bruk montasje'}).status,'clarify'));
 test('locked plan rejects action',()=>throws(()=>make().actions['film:post-decision']({plan:{...plan,status:'locked'}},{decisionId:'edit_preserve_long_takes'}),'plan unavailable or locked'));
 test('duplicate decision rejected',()=>throws(()=>make().actions['film:post-decision']({plan:{...plan,editDecisionIds:['edit_preserve_long_takes']}},{decisionId:'edit_preserve_long_takes'}),'already applied'));
 test('unknown decision rejected',()=>throws(()=>make().actions['film:post-decision']({plan},{decisionId:'invented'}),'unknown film decision'));
 test('wrong project result rejected',()=>throws(()=>make({apply:{...apply,edit:()=>({plan:{...plan,projectId:'other'},decisionId:'edit_preserve_long_takes',alreadyApplied:false})}}).actions['film:post-decision']({plan},{decisionId:'edit_preserve_long_takes'}),'invalid film engine result'));
 test('missing host function rejected',()=>throws(()=>make({apply:{}}),'missing film dependency'));
 return out;
}
for(const c of checks(createFilmPostAdapter,data))test(c.name,()=>assert.ok(c.pass,c.error));

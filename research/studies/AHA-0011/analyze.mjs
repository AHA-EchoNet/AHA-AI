// Node.js >= 24. Run: node analyze.mjs /path/to/locked-FootballManager > results.json
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
const manifest=JSON.parse(readFileSync(new URL('./sources.json',import.meta.url),'utf8'));
assert(process.argv[2],'Provide repository checkout directory');
const root=resolve(process.argv[2]);
for(const f of manifest.files){
 const data=readFileSync(resolve(root,f.path));
 const hash=createHash('sha1').update('blob '+data.length+'\0').update(data).digest('hex');
 assert.equal(hash,f.blobSha,'Source changed: '+f.path);
}
const load=p=>JSON.parse(readFileSync(resolve(root,p),'utf8'));
const {formations}=load('data/hgFootball/formations.json');
const {vocab,knowledge}=load('data/hgFootball/formationKnowledge.json');
const {evaluateFormationMatchup}=await import(pathToFileURL(resolve(root,'src/engine/evaluateFormationMatchup.ts')).href);
const byId=new Map(formations.map(f=>[f.id,f]));
assert.equal(byId.size,formations.length);
assert.equal(new Set(knowledge.map(k=>k.formationId)).size,knowledge.length);
const entries=knowledge.map(k=>{
 const f=byId.get(k.formationId); assert(f);
 assert.equal(k.baseShape,f.baseShape);
 for(const key of Object.keys(vocab.parameterAxes))assert(vocab.parameterAxes[key].includes(k.parameterProfile[key]));
 for(const token of [...k.strongAgainst,...k.weakAgainst])assert(vocab.opponentStyles.includes(token));
 assert(!k.strongAgainst.some(t=>k.weakAgainst.includes(t)));
 return {...k,name:f.name,baseShape:f.baseShape};
});
const scores=new Map(),counts={favourable:0,balanced:0,risky:0},thresholds={1:{favourable:0,balanced:0,risky:0},2:{favourable:0,balanced:0,risky:0},3:{favourable:0,balanced:0,risky:0}};
const classify=(score,threshold)=>score>=threshold?'favourable':score<=-threshold?'risky':'balanced';
const key=(a,b)=>a+'|'+b;
let invariantChecks=0;
for(const a of entries)for(const b of entries){
 if(a.formationId===b.formationId)continue;
 const v=evaluateFormationMatchup(a,b);
 assert.equal(v.score,v.advantages.length-v.risks.length);invariantChecks++;
 assert.equal(v.lean,classify(v.score,2));invariantChecks++;
 assert([...v.yourTokens,...v.opponentTokens].every(t=>vocab.opponentStyles.includes(t)));invariantChecks++;
 counts[v.lean]++;scores.set(key(a.formationId,b.formationId),v.score);
 for(const t of [1,2,3])thresholds[t][classify(v.score,t)]++;
}
let sameShapePairs=0,sameShapeDifferentProfile=0,sameShapeDifferentScore=0,sameShapeDifferentLean=0,reverseScoreChecks=0;
for(let i=0;i<entries.length;i++)for(let j=i+1;j<entries.length;j++){
 const a=entries[i],b=entries[j],sa=scores.get(key(a.formationId,b.formationId)),sb=scores.get(key(b.formationId,a.formationId));
 assert.equal(sa+sb,0);reverseScoreChecks++;
 if(a.baseShape!==b.baseShape)continue;
 sameShapePairs++;
 if(Object.keys(vocab.parameterAxes).some(k=>a.parameterProfile[k]!==b.parameterProfile[k]))sameShapeDifferentProfile++;
 const others=entries.filter(o=>o!==a&&o!==b);
 if(others.some(o=>scores.get(key(a.formationId,o.formationId))!==scores.get(key(b.formationId,o.formationId))))sameShapeDifferentScore++;
 if(others.some(o=>classify(scores.get(key(a.formationId,o.formationId)),2)!==classify(scores.get(key(b.formationId,o.formationId)),2)))sameShapeDifferentLean++;
}
const rowCounts=entries.map(a=>{
 const c={favourable:0,balanced:0,risky:0};for(const b of entries)if(a!==b)c[classify(scores.get(key(a.formationId,b.formationId)),2)]++;
 assert.equal(Object.values(c).reduce((a,b)=>a+b,0),entries.length-1);return {formationId:a.formationId,baseShape:a.baseShape,...c};
});
const exampleA=entries.find(x=>x.formationId==='wm_3223'),exampleB=entries.find(x=>x.formationId==='wm_counter_3223');
assert.equal(exampleA.baseShape,exampleB.baseShape);
const exampleOthers=entries.filter(o=>o!==exampleA&&o!==exampleB);
const exampleDifferentLean=exampleOthers.filter(o=>classify(scores.get(key(exampleA.formationId,o.formationId)),2)!==classify(scores.get(key(exampleB.formationId,o.formationId)),2)).length;
assert.equal(scores.size,entries.length*(entries.length-1));
assert.equal(Object.values(counts).reduce((a,b)=>a+b,0),scores.size);
assert.deepEqual(counts,thresholds[2]);
console.log(JSON.stringify({researchId:'AHA-0011',version:'0.1',design:'deterministic_model_analysis',sourceCommit:manifest.commit,formations:formations.length,knowledgeProfiles:entries.length,baseShapes:new Set(entries.map(a=>a.baseShape)).size,directedComparisons:scores.size,unorderedComparisons:scores.size/2,selfComparisonsExcluded:true,counts,thresholds,systemsWithBothFavourableAndRisky:rowCounts.filter(r=>r.favourable&&r.risky).length,systemsWithoutFavourable:rowCounts.filter(r=>!r.favourable).length,sameShape:{pairs:sameShapePairs,differentParameterProfile:sameShapeDifferentProfile,differentScoreAgainstAtLeastOneThirdSystem:sameShapeDifferentScore,differentLeanAgainstAtLeastOneThirdSystem:sameShapeDifferentLean},example:{systems:[exampleA.formationId,exampleB.formationId],thirdSystems:exampleOthers.length,differentLean:exampleDifferentLean},structuralChecks:invariantChecks,reverseScoreChecks,rows:rowCounts,limitations:['Curated inputs and deterministic score model; no actual match results.','No causal inference, predictive validation or estimated win probabilities.','Counts are directional model outputs, not independent observations.']},null,2));

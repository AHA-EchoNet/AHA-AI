// Shared AHA pilot contract. Only public, original built-in teaching candidates.
const types={question:['domain','prompt','choices','proposedAnswer','explanation','backgroundSources'],concept:['domain','term','definition','example','backgroundSources'],lexicalSense:['sense','pos','terms','forms']};
const languages=['nb','nn','en','pt','es','fr','de','it'];
const str=(v,max=4000)=>typeof v==='string'&&v.trim().length>0&&v.length<=max;
const obj=v=>v!==null&&typeof v==='object'&&!Array.isArray(v);
const norm=v=>v.normalize('NFC').toLowerCase().trim().replace(/\s+/g,' ');
function check(p,type){
  if(!obj(p)||Object.keys(p).some(k=>!types[type].includes(k)))return false;
  if(type==='question'||type==='concept'){
    if(!str(p.domain,80)||!Array.isArray(p.backgroundSources)||p.backgroundSources.length>20||!p.backgroundSources.every(s=>str(s,500)&&s.startsWith('https://')))return false;
    if(type==='concept')return [p.term,p.definition,p.example].every(x=>str(x));
    return str(p.prompt)&&str(p.explanation)&&Array.isArray(p.choices)&&p.choices.length>=2&&p.choices.length<=10&&p.choices.every(s=>str(s))&&new Set(p.choices.map(norm)).size===p.choices.length&&p.choices.includes(p.proposedAnswer);
  }
  if(!str(p.sense)||!['noun','verb','adjective','adverb','conjunction','other'].includes(p.pos)||!obj(p.terms)||!str(p.terms.nb)||Object.keys(p.terms).length<2||!Object.entries(p.terms).every(([k,v])=>languages.includes(k)&&str(v,160))||!obj(p.forms))return false;
  return Object.entries(p.forms).every(([l,f])=>Object.hasOwn(p.terms,l)&&obj(f)&&Object.keys(f).length<=20&&Object.entries(f).every(([k,v])=>/^[a-z][a-zA-Z]{0,39}$/.test(k)&&!['constructor','prototype'].includes(k)&&str(v,160)));
}
export function quarantineBatch(batch){
  if(!obj(batch)||batch.schema!=='aha.knowledge.candidate-batch.v1'||batch.producer!=='sprakkunstakademiet'||batch.version!=='0.4.0'||!Array.isArray(batch.records)||batch.records.length>2000)throw Error('Ugyldig kandidatpakke');
  const ids=new Set(),fingerprints=new Set(),records=[],rejected=[];
  for(const [i,r] of batch.records.entries()){
    if(!obj(r)||!Object.hasOwn(types,r.type)||!str(r.id,100)||!/^sprakkunstakademiet:[a-zA-Z0-9-]+$/.test(r.id)||r.id.startsWith('sprakkunstakademiet:import-')||r.language!==(r.type==='lexicalSense'?'mul':'nb')||!str(r.source,500)||!check(r.payload,r.type)||Object.keys(r).some(k=>!['id','type','language','source','payload'].includes(k))){rejected.push({row:i+1,reason:'invalid-record'});continue;}
    const p=r.payload;const key=r.type+'|'+norm(r.type==='question'?p.prompt:r.type==='concept'?p.term+'|'+p.definition:p.terms.nb+'|'+p.sense);
    if(ids.has(r.id)||fingerprints.has(key)){rejected.push({row:i+1,reason:'duplicate'});continue;}
    ids.add(r.id);fingerprints.add(key);
    records.push({...structuredClone(r),producer:batch.producer,sourceVersion:batch.version,reviewStatus:'draft',rightsStatus:'unverified',crossSourceGroup:null,lookupEligible:false,trainingEligible:false,evaluationEligible:false,disposition:'quarantine'});
  }
  return {schema:'aha.knowledge.quarantine.v1',records,rejected};
}

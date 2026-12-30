// Node 24; run: node analyze.mjs /path/to/locked-fysen-checkout
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {createHash} from 'node:crypto';
const manifest=JSON.parse(readFileSync(new URL('./sources.json',import.meta.url),'utf8'));
assert(process.argv[2],'Supply checked-out Fysen directory');
const root=resolve(process.argv[2]);
const docs=manifest.files.map(f=>{
 const b=readFileSync(resolve(root,f.path));
 assert.equal(createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex'),f.blobSha,f.path);
 return JSON.parse(b);
});
const identity=x=>JSON.stringify([x.section,x.name,x.portion??null,x.note??null]);
function index(rows){
 const map=new Map();
 for(const x of rows){
  assert(x.section&&x.name&&Number.isInteger(x.priceMinor)&&x.priceMinor>0);
  assert.equal(x.publishEligible,false);
  assert(!map.has(identity(x)),'duplicate price identity');
  map.set(identity(x),x.priceMinor);
 }
 return map;
}
const median=a=>{const s=[...a].sort((a,b)=>a-b);return s.length?(s[(s.length-1)>>1]+s[s.length>>1])/2:null};
function compare(a,b){
 const shared=[...a.keys()].filter(k=>b.has(k));
 const pct=shared.map(k=>100*(b.get(k)-a.get(k))/a.get(k));
 const unchanged=pct.filter(x=>x===0).length,up=pct.filter(x=>x>0).length,down=pct.filter(x=>x<0).length;
 const removed=a.size-shared.length,added=b.size-shared.length;
 assert.equal(unchanged+up+down,shared.length);
 assert.equal(a.size+added-removed,b.size);
 return {before:a.size,after:b.size,matched:shared.length,unchanged,up,down,removed,added,medianChangePct:median(pct)};
}
const [base,...rest]=docs;
const r0=base.restaurants[0],m0=r0.menus[0];
assert.equal(r0.currency,'SEK');assert.equal(m0.service,'a-la-carte');
const snapshots=[{date:m0.sourceDeclaredMenuDate,rows:index(m0.items)},...docs.slice(1,4).map(d=>{
 assert.equal(d.currency,'SEK');assert.equal(d.restaurantSlug,r0.restaurantSlugCandidate);assert.equal(d.service,m0.service);assert.equal(d.source,m0.source);assert.equal(d.activationAllowed,false);
 return {date:d.sourceDeclaredMenuDate,rows:index(d.items)};
})];
const adjacent=snapshots.slice(1).map((b,i)=>({from:snapshots[i].date,to:b.date,...compare(snapshots[i].rows,b.rows)}));
const stable=[...snapshots[0].rows.keys()].filter(k=>snapshots.every(s=>s.rows.has(k)&&s.rows.get(k)===snapshots[0].rows.get(k))).length;
const totals=adjacent.reduce((o,r)=>{for(const k of ['matched','unchanged','up','down','removed','added'])o[k]+=r[k];return o},{matched:0,unchanged:0,up:0,down:0,removed:0,added:0});
const oldBase=docs[4].restaurants.find(r=>r.restaurantSlug===docs[5].restaurantSlug),old=docs[5];
assert.equal(oldBase.currency,old.currency);assert.equal(oldBase.source,old.source);assert.equal(old.activationAllowed,false);
const oldMap=index(oldBase.items),oldUnchanged=index(old.unchanged);
for(const [k,p] of oldUnchanged)assert.equal(oldMap.get(k),p);
assert.equal(oldMap.size-oldUnchanged.size,old.replacements.length);
const borg=docs[7],bBase=docs[6].restaurants.find(r=>r.restaurantSlugCandidate===borg.restaurantSlug);
assert.equal(bBase.currency,borg.currency);assert.equal(borg.activationAllowed,false);
const bMap=index(bBase.menus[0].items),seen=new Set();
for(const row of [...borg.rows,...borg.absentHistorical]){
 const k=identity(row);assert.equal(bMap.get(k),row.historicalPriceMinor);assert(!seen.has(k));seen.add(k);
}
assert.equal(seen.size,bMap.size);
const ordinary=borg.rows.filter(x=>x.status==='ordinary-amount-matches'&&x.priceUnitVerified===true);
for(const x of ordinary)assert.equal(x.historicalPriceMinor,x.observedPriceMinor);
const bilingual=borg.rows.filter(x=>Number.isInteger(x.swedishPriceMinor)&&x.swedishPriceMinor===x.englishPriceMinor).length;
const result={researchId:'AHA-0001',version:'0.1',sourceCommit:manifest.commit,sourceStatus:manifest.sourceStatus,sturehof:{snapshots:snapshots.map(s=>({date:s.date,rows:s.rows.size})),totalRows:snapshots.reduce((n,s)=>n+s.rows.size,0),distinctIdentities:new Set(snapshots.flatMap(s=>[...s.rows.keys()])).size,stableAcrossAll:stable,adjacent,adjacentTotals:totals,firstLast:compare(snapshots[0].rows,snapshots.at(-1).rows)},oldIceland:{from:docs[4].reviewDate,to:old.reviewDate,baseline:oldMap.size,unchanged:oldUnchanged.size,replacementIdentities:old.replacements.length,priceConflictRows:old.counts.conflictingPriceRows},borgmastarn:{from:docs[6].reviewDate,to:borg.reviewDate,baseline:bMap.size,ordinaryAmountMatches:ordinary.length,unresolvedUnits:borg.rows.length-ordinary.length,absentSecondAmounts:borg.absentHistorical.length,bilingualAmountMatches:bilingual},limits:['Selected restaurants, short window, manual candidate observations; no production promotion or independent source validation','No raw menu offers or prices exported','No inference to citywide price trends']};
console.log(JSON.stringify(result,null,2));

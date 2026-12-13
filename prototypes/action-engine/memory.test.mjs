import test from 'node:test';
import assert from 'node:assert/strict';
import {createMemory} from './memory.mjs';
function memoryChecks(factory){
 const out=[];const test=(name,fn)=>{try{fn();out.push({name,pass:true});}catch(e){out.push({name,pass:false,error:String(e)});}};
 const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error('Expected '+JSON.stringify(b)+', got '+JSON.stringify(a));};
 const throws=(fn,msg)=>{try{fn();}catch(e){if(e.message===msg)return;throw e;}throw Error('Expected '+msg);};
 const a={actor:'alice',owner:'alice'},f={...a,world:'film',project:'demo'},fm={...a,world:'fm',project:'demo'};
 const note={...f,kind:'project-note',text:'Test a quieter soundtrack',confirmed:true};
 function fixture(opt={}){let t=1000,allowed=true;const m=factory({authorize:()=>allowed,now:()=>t,...opt});return {m,advance:d=>{t+=d*86400000;},revoke:()=>{allowed=false;}};}
 function setup(opt){const x=fixture(opt);x.m.consent({...a,enabled:true});return x;}
 test('disabled by default',()=>eq(fixture().m.exportAll(a),{enabled:false,entries:[]}));
 test('no recall when disabled',()=>eq(fixture().m.recall(f),[]));
 test('no write before opt in',()=>throws(()=>fixture().m.remember(note),'consent required'));
 test('explicit confirmation required',()=>throws(()=>setup().m.remember({...note,confirmed:false}),'confirmation required'));
 test('consent validates boolean',()=>throws(()=>fixture().m.consent({...a,enabled:'yes'}),'invalid consent'));
 test('stores confirmed note',()=>{const {m}=setup();m.remember(note);eq(m.recall(f)[0].text,note.text);});
 test('other world isolated',()=>{const {m}=setup();m.remember(note);eq(m.recall(fm),[]);});
 test('other project isolated',()=>{const {m}=setup();m.remember(note);eq(m.recall({...f,project:'other'}),[]);});
 test('shared project notes blocked',()=>throws(()=>setup().m.remember({...note,shareAcrossWorlds:true}),'project memory cannot be shared'));
 test('shared preferences explicitly enabled',()=>{const {m}=setup();m.remember({...note,kind:'preference',shareAcrossWorlds:true});eq(m.recall({...fm,includeShared:true}).length,1);eq(m.recall(fm),[]);});
 test('shared learning goals allowed',()=>{const {m}=setup();m.remember({...note,kind:'learning-goal',shareAcrossWorlds:true});eq(m.recall({...fm,includeShared:true}).length,1);});
 test('other account denied',()=>throws(()=>setup().m.recall({...f,actor:'bob'}),'forbidden'));
 test('separate account has no records',()=>{const {m}=setup();m.remember(note);eq(m.recall({...f,actor:'bob',owner:'bob'}),[]);});
 test('revoked access denied',()=>{const x=setup();x.revoke();throws(()=>x.m.exportAll(a),'forbidden');});
 test('expires at exact boundary',()=>{const x=setup();x.m.remember({...note,ttlDays:1});x.advance(1);eq(x.m.recall(f),[]);});
 test('not expired prematurely',()=>{const x=setup();x.m.remember({...note,ttlDays:2});x.advance(1);eq(x.m.recall(f).length,1);});
 test('expired entries free capacity',()=>{const x=setup({limit:1});x.m.remember({...note,ttlDays:1});x.advance(1);x.m.remember(note);eq(x.m.recall(f).length,1);});
 test('capacity bounded',()=>{const {m}=setup({limit:1});m.remember(note);throws(()=>m.remember(note),'memory limit');});
 test('reject invalid retention',()=>throws(()=>setup().m.remember({...note,ttlDays:366}),'invalid memory'));
 test('reject blank note',()=>throws(()=>setup().m.remember({...note,text:' '}),'invalid memory'));
 test('reject unsupported memory kind',()=>throws(()=>setup().m.remember({...note,kind:'transcript'}),'invalid memory'));
 test('reject unknown world',()=>throws(()=>setup().m.remember({...note,world:'unknown'}),'invalid scope'));
 test('reject missing project',()=>throws(()=>setup().m.remember({...note,project:''}),'invalid scope'));
 test('reject invalid share flag',()=>throws(()=>setup().m.recall({...f,includeShared:'true'}),'invalid shared flag'));
 test('forget one entry only',()=>{const {m}=setup();const x=m.remember(note);m.remember(note);eq(m.forget({...a,id:x.id}),{removed:true});eq(m.recall(f).length,1);});
 test('withdraw consent clears entries',()=>{const {m}=setup();m.remember(note);m.consent({...a,enabled:false});m.consent({...a,enabled:true});eq(m.recall(f),[]);});
 test('repeated consent preserves entries',()=>{const {m}=setup();m.remember(note);m.consent({...a,enabled:true});eq(m.recall(f).length,1);});
 test('export and recall are detached',()=>{const {m}=setup();m.remember(note);m.exportAll(a).entries[0].text='changed';m.recall(f)[0].text='changed';eq(m.recall(f)[0].text,note.text);});
 return out;
}
for(const c of memoryChecks(createMemory))test(c.name,()=>assert.ok(c.pass,c.error));

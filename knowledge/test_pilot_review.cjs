// Run with node --test knowledge/test_pilot_review.cjs
const test=require('node:test')
const assert=require('node:assert/strict')
const fs=require('node:fs')
const vm=require('node:vm')
const html=fs.readFileSync(__dirname+'/pilot_review.html','utf8')
const script=html.split('<script>')[1].split('</script>')[0]
const context=vm.createContext({})
new vm.Script(script)
vm.runInContext(script.slice(script.indexOf('function audit('),script.indexOf('function message(')),context)
function scan(rows){
 context.data=rows
 return vm.runInContext('findings=audit(data);data.map(r=>[priority(r),...findings.get(r)])',context)
}
function row(text,overrides={}){
 return {decision:'pending',item:{text,language_hint:'nb',flags:[],split:'train',...overrides}}
}
const line='Nå går vi over broen og videre hjem.'
test('case and punctuation across splits alert both sides',()=>{
 const result=scan([row(line),row(line.toUpperCase().replace('.', '!'),{split:'validation'})])
 assert.equal(result[0][0],3)
 assert.equal(result[1][0],3)
})
test('same split and repeated groups remain linear',()=>{
 const data=Array.from({length:10000},()=>row(line))
 assert.ok(scan(data).every(r=>r.includes('Mulig duplikat')))
})
test('short matches do not generate overlap',()=>{
 assert.ok(scan([row('Det var en dag.'),row('Det var en dag.',{split:'validation'})]).every(r=>r[0]===0))
})
test('separate privacy, quality and language priorities',()=>{
 const result=scan([row(line,{flags:['possible_personal_detail']}),row('Ã¸'),row('<br/>'),row(line+'!',{language_hint:'und',split:'validation'})])
 assert.equal(result[0][0],4)
 assert.ok(result[1].includes('Mulig tegnfeil'))
 assert.ok(result[2].includes('Mulige rester av formatering'))
 assert.ok(result[3].includes('Bokmål må avklares'))
 assert.equal(scan([row(line,{language_hint:null})])[0][0],1)
})
test('unchanged evidence and approvals on a synthetic pilot',()=>{
 const data=Array.from({length:410},(_,n)=>row(line+' '+n))
 data[3].decision='accept'
 const before=JSON.stringify(data)
 assert.ok(scan(data).every(r=>r[0]===0))
 assert.equal(JSON.stringify(data),before)
})

function indexFixture(data){
 return {format:'aha-pilot-review-index-v1',advisory_only:true,training_approved:0,
  priority_ids:[data[0].item.sha256],rows:data.map(({item:i})=>({
   sha256:i.sha256,source:i.source,split:i.split,group:i.group,locator:i.locator,
   level:'yellow',reasons:['bokmal_unconfirmed'],
   language:{review_prompts:[],metrics:{word_count:8}},
   content:{topic_candidates:[],genre_signals:[],complexity:{band:'insufficient'}}
  }))}
}
function indexedRows(){
 return [row(line,{source:'literature',group:'a',locator:['a.xml',1],sha256:'a'.repeat(64)}),
 row(line+' mer',{source:'speech',split:'validation',group:'b',locator:'b',sha256:'b'.repeat(64)})]
}
test('bind private index and filter planned records without mutation',()=>{
 const data=indexedRows(),index=indexFixture(data),before=JSON.stringify(data)
 Object.assign(context,{data,index})
 const result=vm.runInContext("findings=audit(data);let bound=bindIndex(data,index);[filteredRows(data,'planned','all','all',bound).length,filteredRows(data,'all','speech','validation',bound).length,filteredRows(data,'planned','speech','all',bound).length]",context)
 assert.deepEqual(Array.from(result),[1,1,0])
 assert.equal(JSON.stringify(data),before)
})
test('reject mismatched locator, missing row and duplicate planned identity',()=>{
 const data=indexedRows()
 for(const change of [x=>x.rows[0].locator=['other.xml',1],x=>x.rows.pop(),x=>x.priority_ids.push(x.priority_ids[0]),x=>x.advisory_only=false]){
  const index=indexFixture(data);change(index);Object.assign(context,{data,index})
  assert.throws(()=>vm.runInContext('bindIndex(data,index)',context))
 }
})

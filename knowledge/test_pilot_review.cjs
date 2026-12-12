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

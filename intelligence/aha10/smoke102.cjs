// Execute the actual exported HTML script in Node with a minimal DOM test double.
const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict');
class Element {
  constructor(){this.children=[];this.value=''}
  add(x){this.children.push(x)}
  append(x){this.add(x)}
  setAttribute(){}
  replaceChildren(){this.children=[]}
  requestSubmit(){this.onsubmit({preventDefault(){}})}
}
const els={}, document={querySelector(s){return els[s]??=new Element()},createElement(){return new Element()}};
const ctx=vm.createContext({document,Option:Element,atob});
const script=fs.readFileSync(process.argv[2],'utf8').split('<script>')[1].split('</script>')[0];
vm.runInContext(script,ctx);
function send(q){
  els.input.value=q;
  els.form.requestSubmit();
  return els['#chat'].children.at(-1).textContent;
}
function check(q,s){const got=send(q);console.log(q,got);assert.equal(got,s)}
const records=[['Operahuset','Oslo','2008'],['Grieghallen','Bergen','1978'],['Nationaltheatret','Oslo','1899']];
let correct=0,total=0;
for(let i=0;i<3;i++){
 for (let j=0;j<2;j++){
   const [name,city,year]=records[(i+j)%3];
   const tests=[['Når åpnet '+name+'?',name+' åpnet i '+year+'.'],['Og byen?',name+' ligger i '+city+'.'],['Fortell om '+name+'?',name+' ligger i '+city+' og åpnet i '+year+'.']];
   for(const begin of ['Hvor ligger ','Hvor er '])tests.push([begin+name+'?',name+' ligger i '+city+'.']);
   tests.push(['Hvilken by ligger '+name+' i?',name+' ligger i '+city+'.']);
   tests.push(['Hvilket år åpnet '+name+'?',name+' åpnet i '+year+'.']);
   tests.push(['Når ble '+name+' åpnet?',name+' åpnet i '+year+'.']);
   for(const [q,expected] of tests){
     let got=send(q);total++;if(got===expected)correct++;else console.log(q,got,expected);
   }
 }
 els['#shuffle'].onclick()
}
console.log(correct,total);assert.equal(correct,total);
els['#persons'].onclick();
check('Hvor bor Ada?','Ada bor i Bergen.');
check('Og Mats?','Mats bor i Oslo.');
check('Og yrket?','Mats er baker.');
els['#places'].onclick();
assert.equal(vm.runInContext("supported(['operahuset','åpnet','i','1978','.'],'operahuset')",ctx),false);
assert.equal(vm.runInContext("supported(['operahuset','åpnet','i','2008','.'],'operahuset')",ctx),true);
assert.equal(els['#links'].children.at(-1).textContent.includes('30 år'),true);
check('Hvor ligger Nationaltheatret?','Det står ikke i teksten.');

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
check('Hvor bor Ada?','Ada bor i Bergen.');
check('Og Mats?','Mats bor i Oslo.');
check('Hva jobber Ada som?','Ada er lærer.');
check('Og bosted?','Ada bor i Bergen.');
check('Fortell om Mats','Mats bor i Oslo og er baker.');
check('Hvor bor Kari?','Det står ikke i teksten.');
vm.runInContext("fields[1].value='oslo';fields[2].value='baker';fields[4].value='bergen';fields[5].value='lærer';refresh()",ctx);
check('Hvor bor Ada?','Ada bor i Oslo.');
check('Og yrket?','Ada er baker.');
check('Hva jobber Mats som?','Mats er lærer.');
check('Hvor bor Mats?','Mats bor i Bergen.');
if(script.includes("function resolveQuestion")){
  check("Og yrket?","Mats er lærer.");
  check("Og Ada?","Ada er baker.");
  check("Og byen?","Ada bor i Oslo.");
  vm.runInContext("fields[0].value='sara';fields[1].value='ålesund';fields[2].value='biolog';refresh()",ctx);
  check("Og yrket?","Spør først om en person.");
  check("Hvilken by er Sara hjemme i?","Sara bor i Ålesund.");
  check("Og yrket?","Sara er biolog.");
  check("Og Mats?","Mats er lærer.");
  check("Og bosted?","Mats bor i Bergen.");
}

const assert=require("node:assert/strict");
const test=require("node:test");
const {search}=require("./search.js");
const data={mode:"demo",stopwords:["hva","er","det"],rows:[
 {id:"a",title:"Fotosyntese",text:"Planter bruker lys."},
 {id:"b",title:"Bok",text:"Jeg leser en bok."},
 {id:"c",title:"Åse",text:"Åse leser."}]};
test("title and body lookup",()=>{
 assert.equal(search(data,"Hva er fotosyntese?")[0].id,"a");
 assert.equal(search(data,"planter")[0].id,"a");
});
test("stop words and unknown",()=>{
 assert.deepEqual(search(data,"Hva er det?"),[]);
 assert.deepEqual(search(data,"kvantebanan"),[]);
});
test("Unicode and threshold",()=>{
 assert.equal(search(data,"A\u030ase")[0].id,"c");
 assert.deepEqual(search(data,"bok ukjent ekstra"),[]);
});
test("no production mode",()=>assert.throws(()=>search({...data,mode:"reviewed"},"Bok")));

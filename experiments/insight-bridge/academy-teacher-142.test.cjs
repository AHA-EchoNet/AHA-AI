"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const {teacher,features,varied,bank,fit,assess,labels,predict}=require("./academy-teacher-142.cjs");
const saved=require("./academy-142.json");
const probes=["new","free","blind"];

test("Teacher preserves polarity, alternatives and uncertainty in both orders",()=>{
  const one={kind:"påstand",event:"strømbruddet"};
  for(const [kind,event,target] of [
    ["dokumenthenvisning",one.event,0],["avvist",one.event,1],
    ["påstand","vannlekkasjen",2],["hypotese",one.event,3],["rekkefølge",one.event,3]
  ]){
    const two={kind,event};
    for(const pair of [[one,two],[two,one]])assert.equal(teacher("hallen",pair),target);
  }
});

test("Probe sentences are unseen and class support is explicit",()=>{
  const seen=new Set(bank("varied").flatMap(r=>[r.x,r.y]));
  for(const k of probes){
    const rows=bank(k);
    assert.deepEqual(labels.map((_,i)=>rows.filter(r=>r.label===i).length),[8,16,36,120]);
    for(const {x,y} of rows)assert.ok(!seen.has(x)&&!seen.has(y));
  }
});

for(const [name,vector] of [["train",features],["varied",varied]]){
  test(name+" reproduces all confusion matrices from training and checkpoint",()=>{
    assert.deepEqual(saved.labels,labels);
    const trained=fit(bank(name),vector);
    for(const k of [name,...probes]){
      const rows=bank(k);
      for(const w of [trained,saved[name].w]){
        assert.deepEqual(assess(w,rows,vector),saved[name].results[k]);
        for(const {x,y} of rows){
          const {p}=predict(w,vector(x,y));
          assert.ok(p.every(t=>Number.isFinite(t)&&t>=0));
          assert.ok(Math.abs(p.reduce((a,b)=>a+b)-1)<1e-10);
        }
      }
    }
  });
}

test("Known failure on unseen denial remains visible",()=>{
  const {w}=saved.varied;
  const r=bank("blind").find(r=>r.label===1);
  assert.equal(labels[predict(w,varied(r.x,r.y)).answer],"samsvar");
  assert.equal(saved.varied.results.blind.matrix[1][0],16);
});

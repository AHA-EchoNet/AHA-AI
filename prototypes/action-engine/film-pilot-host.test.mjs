import assert from "node:assert/strict";
import {test} from "node:test";
import {mkdtempSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {startFilmPilot} from "./film-pilot-host.mjs";
test("private FilmMaker pilot HTTP workflow and restart",async()=>{
 const directory=mkdtempSync(join(tmpdir(),"aha-film-ui-"));let server;
 try{
  server=await startFilmPilot({directory});
  async function session(){
   const page=await fetch(server.origin);assert.equal(page.status,200);
   assert.match(page.headers.get("content-security-policy"),/frame-ancestors 'none'/);
   const html=await page.text(),token=html.match(/name="film-token" content="([a-f0-9]+)"/)[1];
   const headers={"x-film-token":token};
   const read=async()=>{const r=await fetch(server.origin+"/api/state",{headers});assert.equal(r.status,200);return r.json();};
   const request=async(body,override={})=>{const r=await fetch(server.origin+"/api/action",{method:"POST",headers:{...headers,origin:server.origin,"content-type":"application/json",...override},body:JSON.stringify(body)});return {code:r.status,...await r.json()};};
   return {read,request};
  }
  const s=await session(),before=await s.read();
  assert.equal((await fetch(server.origin+"/api/state")).status,403);
  assert.equal((await s.request({action:"request",revision:0,index:0,text:"Bruk 85 mm objektiv"},{origin:"https://example.invalid"})).code,403);
  assert.equal((await s.request({action:"request",revision:0,index:0,text:"Registrer revisjonsgrunnlaget"})).result.status,"confirmation-required");
  assert.equal((await s.read()).historyCount,0);
  assert.equal((await s.request({action:"request",revision:0,index:0,text:"Registrer revisjonsgrunnlaget",confirmed:true})).result.status,"recorded");
  const proposal=await s.request({action:"request",revision:0,index:1,text:"Bruk 70 mm objektiv"});
  assert.equal(proposal.code,200,JSON.stringify(proposal));assert.equal(proposal.result.status,"preview");assert.equal(proposal.state.scene.lines[1].cameraSetup.lens,50);
  assert.deepEqual((await s.read()).preview.changes,proposal.result.changes);
  assert.equal((await s.request({action:"apply",revision:0,id:proposal.result.id})).code,409);
  const applied=await s.request({action:"apply",revision:0,id:proposal.result.id,confirmed:true});
  assert.equal(applied.result.applied,true);assert.equal(applied.state.scene.lines[1].cameraSetup.lens,70);
  assert.equal((await s.request({action:"request",revision:0,index:0,text:"Analyser dramaturgien i scenen"})).code,409);
  assert.equal((await s.request({action:"request",revision:1,index:0,text:"Registrer ny revisjonskontroll",confirmed:true})).result.status,"recorded");
  const undo=await s.request({action:"undo",revision:1,id:applied.result.id,confirmed:true});
  assert.equal(undo.result.undone,true);assert.deepEqual(undo.state.scene,before.scene);
  const team=await s.request({action:"request",revision:2,index:0,text:"Bygg opp spenningen med regi, kamera og lys"});
  assert.equal(team.code,200,JSON.stringify(team));assert.equal(team.result.status,"preview");assert.equal(new Set(team.result.changes.map(c=>c.specialist)).size,3);
  assert.equal((await s.request({action:"discard",revision:2,id:team.result.id})).result.discarded,true);
  assert.deepEqual((await s.read()).scene,before.scene);
  const analysis=await s.request({action:"request",revision:2,index:0,text:"Analyser dramaturgien i scenen"});
  assert.equal(analysis.result.status,"review");assert.ok(analysis.result.observations.length>=3);
  assert.equal((await s.read()).revision,2);
  await server.close();server=await startFilmPilot({directory});
  const next=await session(),after=await next.read();assert.equal(after.revision,2);assert.equal(after.historyCount,2);assert.deepEqual(after.scene,before.scene);
  assert.equal(after.pending,null);assert.equal(after.undo,null);
  const history=await next.request({action:"request",revision:2,index:0,text:"Vis filmens revisjonshistorikk"});
  assert.deepEqual(history.result.history.entries.map(e=>e.plan.revision),[0,1]);
 }finally{if(server)await server.close();rmSync(directory,{recursive:true,force:true});}
});
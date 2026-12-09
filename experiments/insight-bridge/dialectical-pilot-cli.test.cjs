"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const {main}=require("./dialectical-pilot-cli.cjs");
const root=process.env.AHA_UPSTREAM_ROOT;
if(!root)throw Error("AHA_UPSTREAM_ROOT required");
test("CLI fails before loading SDK without explicit permission, budget or key",async()=>{
  const deps={env:{},loadClient:()=>{throw Error("unexpected SDK load");}};
  await assert.rejects(main(["pilot",root,"test","1"],deps),/Usage/);
  await assert.rejects(main(["pilot",root,"test","13","--allow-paid-synthetic"],deps),/budget/);
  await assert.rejects(main(["pilot",root,"test","1","--allow-paid-synthetic"],deps),/API_KEY/);
});
test("CLI invokes injected SDK with no retries and fixed synthetic budget",async()=>{
  let calls=0,output="";
  class Fake{
    constructor(opts){
      assert.equal(opts.maxRetries,0);
      assert.equal(opts.timeout,60000);
      this.responses={create:async req=>{
        calls++;
        const p=JSON.parse(req.input[1].content);
        return {output_parsed:{request_id:p.request_id,relation:"insufficient_evidence",contribution:null,
          reason:"Test",prior_evidence_index:null,incoming_evidence_index:null,open_question:null,uncertainty:"Test"}};
      }};
    }
  }
  await main(["pilot",root,"test","1","--allow-paid-synthetic"],
    {env:{OPENAI_API_KEY:"test-not-a-real-key"},loadClient:()=>Fake,write:s=>output+=s});
  const r=JSON.parse(output);
  assert.equal(calls,1);assert.equal(r.provider_calls,1);
  assert.equal(r.mode,"synthetic");assert.equal(r.canonical_write,false);
});

"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const result=require("./academy-holdout-149.json");
test("149 extended holdout records both gains and regressions",()=>{
  assert.equal(result.candidates,332);
  for(const group of [result.all,result.noSharedFiveWords]){
    const {paragraphs,continuity}=group;
    assert.equal(paragraphs.unstable,0);
    assert.equal(continuity.full.n,continuity.prefix.n);
    assert.ok(continuity.full.n<=group.documents && paragraphs.n<=group.documents);
    for(const sample of [paragraphs,continuity.full,continuity.prefix]){
      assert.ok(sample.base>0 && sample.base<=sample.n);
      assert.ok(sample.ranked>0 && sample.ranked<=sample.n);
    }
  }
  assert.equal(result.all.documents,326);
  assert.equal(result.noSharedFiveWords.documents,310);
});
test("149 reproduce scores from the complete pinned History-Go manifest",{
  skip:process.env.AUDIT_149!=="1"
},()=>{
  assert.deepEqual(require("./academy-holdout-149.cjs").audit(),result);
});

const fs=require("node:fs");
const path=require("node:path");
const assert=require("node:assert/strict");
const [site,ref]=process.argv.slice(2);
const {create}=require(path.resolve(site,"micro-runtime.js"));
const raw=fs.readFileSync(path.join(site,"micro-weights.js"),"utf8");
const bundle=JSON.parse(raw.replace(/^globalThis\.AHA_MICRO_WEIGHTS = /,"").trim().replace(/;$/,""));
const model=create(bundle);
const cases=JSON.parse(fs.readFileSync(ref,"utf8")).cases;
let max=0;
for(const c of cases){
  assert.deepEqual(model.encode(c.prompt),c.encoded);
  const logits=model.logits([257,...c.encoded].slice(-bundle.config.block));
  for(let i=0;i<logits.length;i++)max=Math.max(max,Math.abs(logits[i]-c.logits[i]));
  assert.deepEqual(model.generate(c.prompt,8).ids,c.generated);
}
assert.ok(max<0.0002,"PyTorch/JS logit difference "+max);
console.log(JSON.stringify({parity_cases:cases.length,max_logit_error:max,greedy_sequences_match:true}));

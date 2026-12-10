"use strict";
// AHA AI delegates quality validation to the existing canonical engine.
// This is a read-only synthetic integration, not a second evaluator.
const fs=require("node:fs"),path=require("node:path"),{createHash}=require("node:crypto");
const {pathToFileURL}=require("node:url");
const pin=require("./canonical-quality-pin.json");
function verify(root){
  if(typeof root!=="string"||!root.trim())throw Error("Canonical checkout required");
  const base=fs.realpathSync(root);
  for(const [name,expected] of Object.entries(pin.files)){
    const full=path.join(base,name);
    if(fs.realpathSync(full)!==full)throw Error("Unexpected canonical file path: "+name);
    const bytes=fs.readFileSync(full);
    const actual=createHash("sha1").update("blob "+bytes.length+"\0").update(bytes).digest("hex");
    if(actual!==expected)throw Error("Canonical file hash mismatch: "+name);
  }
  return base;
}
async function openCanonicalQuality(root){
  const base=verify(root);
  const importFile=name=>import(pathToFileURL(path.join(base,name)).href);
  const model=await importFile("server/ahaDialecticalModelPilotV1.js");
  const review=await importFile("server/ahaDialecticalQualityReviewV1.js");
  return Object.freeze({
    reference(){verify(base);return model.validateAuthoredDialecticalReference();},
    worksheet(report){verify(base);return review.makeDialecticalQualityWorksheet(report);},
    score(report,judgment){verify(base);return review.scoreDialecticalQualityWorksheet(report,judgment);},
    // No paid or arbitrary-input inference is exposed. The adapter is supplied
    // explicitly by the local caller and can only receive the fixed benchmark.
    runLocal(options){verify(base);return model.runLocalSyntheticDialecticalBenchmark(options);}
  });
}
async function main(){
  const [root,command,reportPath,reviewPath,...extra]=process.argv.slice(2);
  if(extra.length||!["reference","worksheet","score"].includes(command)||
     (command==="reference"&&(reportPath||reviewPath))||
     (command==="worksheet"&&(!reportPath||reviewPath))||
     (command==="score"&&(!reportPath||!reviewPath)))throw Error("Usage: canonical-quality.cjs UPSTREAM reference | worksheet REPORT | score REPORT REVIEW");
  const api=await openCanonicalQuality(root);
  const read=p=>{const b=fs.readFileSync(p);if(b.length>512000)throw Error("Synthetic report too large");return JSON.parse(b);};
  const result=command==="reference"?api.reference():command==="worksheet"?api.worksheet(read(reportPath)):api.score(read(reportPath),read(reviewPath));
  process.stdout.write(JSON.stringify(result,null,2)+"\n");
}
module.exports={openCanonicalQuality,verify,pin};
if(require.main===module)main().catch(e=>{console.error(e.message);process.exitCode=1;});

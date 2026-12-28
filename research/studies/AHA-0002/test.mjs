import assert from "node:assert/strict";
import {mkdtempSync,writeFileSync,mkdirSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join,dirname} from "node:path";
import {createHash} from "node:crypto";
import {analyze,run} from "./analyze.mjs";
const root=mkdtempSync(join(tmpdir(),"aha-test-"));
try{
 const write=(p,content)=>{const dest=join(root,p); mkdirSync(dirname(dest),{recursive:true}); const b=Buffer.from(JSON.stringify(content));writeFileSync(dest,b);return {path:p,blobSha:createHash("sha1").update(Buffer.from("blob "+b.length+"\0")).update(b).digest("hex")}};
 const paths=["places/by/oslo/oslo_s.json","places/sport/europa/norway/oslo_sport/test.json","places/by/oslo/disabled.json","places/by/akershus/test.json"];
 const manifest={files:paths}, index=[{id:"oslo_s",sourceFile:paths[0],lat:59.91,lon:10.75,coordStatus:"verified",category:"by"},{id:"stadion",sourceFile:paths[1],lat:59.92,lon:10.75,coordStatus:"candidate",category:"sport"},{id:"other",sourceFile:paths[3],lat:59.93,lon:10.75,coordStatus:"verified",category:"by"}], exclusions={disabledPlaceIds:["disabled"]};
 const excluded=write("data/"+paths[2],{id:"disabled"});
 const src={files:[{role:"manifest",...write("data/manifest.json",manifest)},{role:"index",...write("data/index.json",index)},{role:"exclusions",...write("data/exclusions.json",exclusions)},{role:"builder",...write("tools/build.json",{})}],excludedSources:[{path:paths[2],sha:excluded.blobSha,id:"disabled"}]};
 const r=run(root,src);
 assert.equal(r.strict.records,1);assert.equal(r.expanded.records,2);assert.equal(r.expanded.verifiedCoordinateStatus,1);assert.equal(r.expanded.distanceBands["0–<1 km"],1);assert.equal(r.expanded.distanceBands["1–<3 km"],1);assert.equal(r.missingAllExplicitlyDisabled,true);
 assert.throws(()=>run(root,{...src,files:src.files.map(f=>f.role==="index"?{...f,blobSha:"0".repeat(40)}:f)}),/Wrong source blob/);
 assert.throws(()=>run(root,{...src,excludedSources:[]}),/Source reconciliation failed/);
 console.log("8 assertions passed");
}finally{rmSync(root,{recursive:true,force:true})}

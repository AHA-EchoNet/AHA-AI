// AHA-0002: deterministic analysis of a pinned HistoryGo checkout.
import {readFileSync} from "node:fs";
import {join} from "node:path";
import {createHash} from "node:crypto";
import {pathToFileURL} from "node:url";

export function analyze(manifest,index,exclusions,excludedSources){
  const count=items=>Object.fromEntries(Object.entries(items.reduce((a,k)=>(a[k]=(a[k]||0)+1,a),{})).sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0])));
  const strict=p=>/^places\/[^/]+\/oslo\//.test(p);
  const broad=p=>strict(p)||/^places\/sport\/europa\/norway\/(?:oslo_sport|places_oslo_[^/]+)\//.test(p);
  const valid=p=>Number.isFinite(p.lat)&&Number.isFinite(p.lon)&&Math.abs(p.lat)<=90&&Math.abs(p.lon)<=180;
  const verified=p=>["verified","verified_geometry","verified_historical_source"].includes(p.coordStatus);
  const sourceSet=new Set(index.map(p=>p.sourceFile)), manifestSet=new Set(manifest.files);
  const missing=manifest.files.filter(p=>!sourceSet.has(p));
  const unknown=index.filter(p=>!manifestSet.has(p.sourceFile));
  const missingMap=new Map(excludedSources.map(p=>[p.path,p.id]));
  const disabledSet=new Set(exclusions.disabledPlaceIds);
  const osloS=index.find(p=>p.id==="oslo_s");
  if(!osloS||!valid(osloS))throw Error("missing Oslo S anchor");
  const km=p=>{const rad=Math.PI/180,dlat=(p.lat-osloS.lat)*rad,dlon=(p.lon-osloS.lon)*rad,q=Math.sin(dlat/2)**2+Math.cos(osloS.lat*rad)*Math.cos(p.lat*rad)*Math.sin(dlon/2)**2;return 6371.0088*2*Math.asin(Math.min(1,Math.sqrt(q)))};
  const band=p=>{if(!valid(p))return "invalid";const d=km(p);return d<1?"0–<1 km":d<3?"1–<3 km":d<5?"3–<5 km":"5+ km"};
  function summarize(rows){const validRows=rows.filter(valid);return {records:rows.length,uniqueIds:new Set(rows.map(p=>p.id)).size,validCoordinates:validRows.length,verifiedCoordinateStatus:rows.filter(verified).length,categories:count(rows.map(p=>p.category??"(missing)")),coordinateStatuses:count(rows.map(p=>p.coordStatus??"(missing)")),distanceBands:count(rows.map(band)),verifiedDistanceBands:count(rows.filter(verified).map(band))}}
  const s=index.filter(p=>strict(p.sourceFile)),b=index.filter(p=>broad(p.sourceFile));
  const districtsNotValidated=true;
  const report={method:"Exploratory catalog coverage, not municipality census or population inference",districtsNotValidated,totalManifestPaths:manifest.files.length,totalIndexRecords:index.length,missingManifestPaths:missing.length,missingAllExplicitlyDisabled:missing.every(p=>disabledSet.has(missingMap.get(p))),indexUnknownSourcePaths:unknown.length,duplicateManifestPaths:manifest.files.length-manifestSet.size,duplicateIndexSourcePaths:index.length-sourceSet.size,indexDisabledIds:index.filter(p=>disabledSet.has(p.id)).length,reference:{id:osloS.id,lat:osloS.lat,lon:osloS.lon},strict:summarize(s),expanded:summarize(b),expandedManifestPaths:manifest.files.filter(broad).length,scopeAdditional:b.length-s.length};
  return report;
}

function gitBlobSha(bytes) {
  return createHash("sha1").update(Buffer.from("blob "+bytes.length+"\0")).update(bytes).digest("hex");
}
export function run(root, provenance) {
  const lockedRead = (path,sha) => {
    const bytes=readFileSync(join(root,path));
    if (gitBlobSha(bytes)!==sha) throw Error("Wrong source blob: "+path);
    return bytes;
  };
  const lookup=Object.fromEntries(provenance.files.map(f=>[f.role,lockedRead(f.path,f.blobSha)]));
  const excluded=provenance.excludedSources.map(f=>{
    const row=JSON.parse(lockedRead("data/"+f.path,f.sha));
    if(row.id!==f.id) throw Error("Wrong excluded source ID: "+f.path);
    return {path:f.path,id:row.id};
  });
  const out=analyze(JSON.parse(lookup.manifest),JSON.parse(lookup.index),JSON.parse(lookup.exclusions),excluded);
  if(!out.missingAllExplicitlyDisabled||out.indexUnknownSourcePaths||out.duplicateManifestPaths||out.duplicateIndexSourcePaths||out.indexDisabledIds) throw Error("Source reconciliation failed");
  if(out.expanded.uniqueIds!==out.expanded.records||out.expanded.validCoordinates!==out.expanded.records) throw Error("Duplicate ID or invalid coordinates");
  return out;
}
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  if(process.argv.length!==4) throw Error("Usage: node analyze.mjs /path/to/history-go research/studies/AHA-0002/sources.json");
  const provenance=JSON.parse(readFileSync(process.argv[3],"utf8"));
  console.log(JSON.stringify(run(process.argv[2],provenance),null,2));
}

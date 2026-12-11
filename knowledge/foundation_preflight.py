"""Local, metadata-only validation of a bounded foundation review plan.

Use existing exact Git blob checks and existing source-review adapters.
Do not export content, approve candidates, or import a training corpus.
"""
import argparse
import json
import os
import re
from collections import Counter
from pathlib import Path
from library_readiness import private_destination
from private_review_stage import read_blob, MAX_FILES, MAX_TOTAL_BYTES
from source_review import ADAPTERS, prepare, source_identity

def preflight(plan,checkouts,out):
    out=private_destination(out)
    if set(plan)!={"format","sources"} or plan["format"]!="aha-private-review-plan-v1":
        raise ValueError("Unsupported review plan")
    sources=plan["sources"]
    if not isinstance(sources,list) or not 1<=len(sources)<=MAX_FILES:
        raise ValueError("Source count limit")
    seen=set();blobs=set();total=0;ready=[];results=[]
    for item in sources:
        if set(item)!={"adapter","repository","revision","path","git_blob"}:
            raise ValueError("Unexpected source fields")
        kind,repo,rev,path,blob=(item[k] for k in ("adapter","repository","revision","path","git_blob"))
        source_identity(kind,repo,rev,path)
        if not isinstance(blob,str) or not re.fullmatch(r"[a-f0-9]{40}",blob):
            raise ValueError("Pin exact Git blob")
        key=(repo,path)
        if key in seen or blob in blobs:
            raise ValueError("Duplicate source or blob")
        seen.add(key);blobs.add(blob)
        if repo not in checkouts:
            raise ValueError("Missing local checkout")
        # Integrity and budget errors abort the whole batch; no output on failure.
        raw=read_blob(checkouts[repo],rev,path,blob)
        total+=len(raw)
        if total>MAX_TOTAL_BYTES:raise ValueError("Batch byte limit")
        record={**item,"bytes":len(raw)}
        try:
            queue=prepare(raw,kind,repo,rev,path)
            decisions=queue[ADAPTERS[kind][2]]
        except (ValueError,KeyError,TypeError,AttributeError,IndexError) as exc:
            # Keep only error class. Exception text may contain source material.
            results.append({**record,"status":"schema_blocked","error_class":type(exc).__name__})
            continue
        if any(d.get(k) is not False for d in decisions.values()
               for k in ("training_approved","redistribution_approved","public_content")):
            raise ValueError("Unexpected preapproval")
        if not decisions:
            results.append({**record,"status":"no_candidates","candidates":0,"excluded":queue["excluded_candidates"]})
            continue
        ready.append(item)
        results.append({**record,"status":"ready_for_local_review","candidates":len(decisions),
                        "excluded":queue["excluded_candidates"]})
    report={"format":"aha-foundation-preflight-v1","mode":"local_metadata_only",
            "files":len(sources),"bytes":total,"status_counts":dict(Counter(r["status"] for r in results)),
            "review_candidates":sum(r.get("candidates",0) for r in results),"training_approved":0,
            "production_corpus_created":False,"source_text_exported":False,"rows":results}
    # Outputs contain only exact plan metadata and aggregate counts, no review decisions.
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    for name,payload in [("preflight-report.json",report),
                         ("ready-plan.json",{"format":"aha-private-review-plan-v1","sources":ready})]:
        fd=os.open(out/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(payload,f,ensure_ascii=False,indent=2);f.write("\n")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path)
    p.add_argument("--checkout",nargs=2,action="append",required=True,metavar=("REPOSITORY","LOCAL_PATH"))
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    checkouts=dict(a.checkout)
    if len(checkouts)!=len(a.checkout):p.error("Duplicate checkout")
    r=preflight(json.loads(a.plan.read_text(encoding="utf-8")),checkouts,a.out)
    print(json.dumps({k:r[k] for k in ("files","bytes","status_counts","review_candidates","training_approved")},indent=2))

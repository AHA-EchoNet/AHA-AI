"""Stage metadata-only review queues from exact locally checked-out Git blobs."""
import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

from library_readiness import private_destination
from source_review import ADAPTERS, prepare, source_identity

MAX_FILES=128
MAX_FILE_BYTES=8_000_000
MAX_TOTAL_BYTES=32_000_000


def git(checkout,*args):
    return subprocess.run(["git","-C",str(checkout),*args],check=True,
                          stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20).stdout


def blob_id(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()


def read_blob(checkout,revision,path,expected):
    if git(checkout,"rev-parse",revision+"^{commit}").decode().strip()!=revision:
        raise ValueError("Commit mismatch")
    spec=revision+":"+path
    if git(checkout,"rev-parse",spec).decode().strip()!=expected:
        raise ValueError("Blob mismatch")
    if git(checkout,"cat-file","-t",expected).decode().strip()!="blob":
        raise ValueError("Not a blob")
    size=int(git(checkout,"cat-file","-s",expected))
    if not 1<=size<=MAX_FILE_BYTES:
        raise ValueError("Blob size limit")
    raw=git(checkout,"cat-file","blob",expected)
    if len(raw)!=size or blob_id(raw)!=expected:
        raise ValueError("Blob bytes mismatch")
    return raw


def stage(plan,checkouts,out):
    out=private_destination(out)
    if set(plan)!={"format","sources"} or plan["format"]!="aha-private-review-plan-v1":
        raise ValueError("Unsupported review plan")
    sources=plan["sources"]
    if not isinstance(sources,list) or not 1<=len(sources)<=MAX_FILES:
        raise ValueError("Source count limit")
    seen=set()
    queues=[]
    total_bytes=0
    for item in sources:
        if set(item)!={"adapter","repository","revision","path","git_blob"}:
            raise ValueError("Unexpected source fields")
        kind,repo,rev,path=(item[k] for k in ("adapter","repository","revision","path"))
        source_identity(kind,repo,rev,path)
        blob=item["git_blob"]
        if not isinstance(blob,str) or not re.fullmatch(r"[a-f0-9]{40}",blob):
            raise ValueError("Pin exact Git blob")
        key=(repo,path)
        if key in seen:
            raise ValueError("Duplicate source path")
        seen.add(key)
        if repo not in checkouts:
            raise ValueError("Missing local checkout for "+repo)
        raw=read_blob(checkouts[repo],rev,path,blob)
        total_bytes+=len(raw)
        if total_bytes>MAX_TOTAL_BYTES:
            raise ValueError("Batch byte limit")
        queue=prepare(raw,kind,repo,rev,path)
        decisions=queue[ADAPTERS[kind][2]]
        if any(d[k] is not False for d in decisions.values()
               for k in ("training_approved","redistribution_approved","public_content")):
            raise ValueError("Unexpected preapproval")
        name=f"review-{len(queues)+1:03d}.json"
        queues.append((name,queue,{**item,"queue":name,"source_sha256":queue["sha256"],
                                  "candidates":len(decisions),"excluded":queue["excluded_candidates"]}))
    report={"format":"aha-private-review-stage-v1","sources":[v[2] for v in queues],
            "source_files":len(queues),"candidates":sum(v[2]["candidates"] for v in queues),
            "training_approved":0,"production_corpus_created":False,
            "warning":"Verified local Git bytes, not verified rights or editorial claims."}
    # Validate the complete batch before creating any output directory.
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    for name,payload in [(n,q) for n,q,_ in queues]+[("stage-report.json",report)]:
        fd=os.open(out/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(payload,f,ensure_ascii=False,indent=2)
            f.write("\n")
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path)
    p.add_argument("--checkout",nargs=2,action="append",required=True,metavar=("REPOSITORY","LOCAL_PATH"))
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    checkouts=dict(a.checkout)
    if len(checkouts)!=len(a.checkout):
        p.error("Duplicate checkout")
    report=stage(json.loads(a.plan.read_text(encoding="utf-8")),checkouts,a.out)
    print(json.dumps({"source_files":report["source_files"],"candidates":report["candidates"],
                      "training_approved":0,"production_corpus_created":False},indent=2))

"""Prepare local, unapproved review queues for the two AHA language libraries."""
import argparse
import json
import os
from pathlib import Path
from collections import Counter

import aha_language
import aha_idiom
from source_review import prepare

REPO="EchoNetAHA/AHA-EchoNet"


def inspect(raw,kind,revision):
    path=aha_language.PATH if kind=="language" else aha_idiom.PATH if kind=="idiom" else None
    if path is None:
        raise ValueError("Unsupported library")
    queue=prepare(raw,kind,REPO,revision,path)
    doc=json.loads(raw)
    rows=doc["entries"]
    if kind=="language":
        source_ready=sum(bool(aha_language.verified_sources(r)) for r in rows)
        editorial_ready=len(queue["entries"])
    else:
        source_ready=len(queue["entries"])
        editorial_ready=sum(r["status"] in aha_idiom.REVIEWED and
                            bool(aha_idiom.meaning_sources(r)) for r in rows)
    report={"adapter":kind,"path":path,"sha256":queue["sha256"],
            "entries":len(rows),"editorial_status":dict(sorted(Counter(r["status"] for r in rows).items())),
            "source_supported":source_ready,"editorial_and_source_ready":editorial_ready,
            "queued_for_review":len(queue["entries"]),
            "excluded_candidates":queue["excluded_candidates"],
            "training_approved":0,"redistribution_approved":0}
    return queue,report


def private_destination(out):
    out=Path(out).expanduser().resolve()
    if out.exists():
        raise FileExistsError(out)
    if any((p/".git").exists() for p in (out,*out.parents)):
        raise ValueError("Review queues must remain outside Git worktrees")
    return out


def build(language_raw,idiom_raw,revision,out):
    out=private_destination(out)
    language,lr=inspect(language_raw,"language",revision)
    idiom,ir=inspect(idiom_raw,"idiom",revision)
    report={"format":"aha-library-review-readiness-v1","repository":REPO,
            "revision":revision,"libraries":[lr,ir],
            "total_entries":lr["entries"]+ir["entries"],
            "total_queued_for_review":lr["queued_for_review"]+ir["queued_for_review"],
            "total_editorial_and_source_ready":lr["editorial_and_source_ready"]+ir["editorial_and_source_ready"],
            "training_approved":0,"production_corpus_created":False,
            "warning":"Source support is not permission or independent factual verification."}
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    for name,payload in [("language-review.json",language),("idiom-review.json",idiom),("readiness.json",report)]:
        fd=os.open(out/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(payload,f,ensure_ascii=False,indent=2)
            f.write("\n")
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("language",type=Path)
    p.add_argument("idiom",type=Path)
    p.add_argument("--revision",required=True)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    print(json.dumps(build(a.language.read_bytes(),a.idiom.read_bytes(),a.revision,a.out),
                     ensure_ascii=False,indent=2))

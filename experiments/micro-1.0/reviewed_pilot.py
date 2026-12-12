"""Local-only pilot training on an explicitly reviewed, pinned AHA corpus."""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"knowledge"))
from aha_tokenizer import checked_trainer_rows, fit, evaluate

# Conservative limits for the current CPU trainer and quadratic BPE fitting.
MIN_TRAIN=100
MIN_VALIDATION=20
MIN_TRAIN_GROUPS=10
MIN_VALIDATION_GROUPS=3
MAX_TRAIN_BYTES=2_000_000
MAX_VALIDATION_BYTES=500_000


def preflight(root,corpus_id):
    if not re.fullmatch(r"[0-9a-f]{64}",corpus_id):
        raise ValueError("Pin the exact frozen corpus SHA-256")
    stats={}
    owners={}
    for split in ("train","validation"):
        cid,mode,rows,split_sha=checked_trainer_rows(root,split)
        if cid!=corpus_id or mode!="reviewed":
            raise ValueError("Expected pinned reviewed corpus; demo is not permitted")
        groups=set()
        kinds=Counter()
        size=0
        local_ids=set()
        for row in rows:
            group=row["group_id"]
            if row["id"] in local_ids:
                raise ValueError("Duplicate trainer ID")
            local_ids.add(row["id"])
            groups.add(group)
            facts=row.get("canonical_fact_ids")
            url=urlparse(row["source"]["url"])
            if (url.scheme!="https" or not url.hostname or url.hostname=="invalid"
                    or url.hostname.endswith(".invalid") or url.username or url.password
                    or not isinstance(facts,list) or not facts
                    or not all(isinstance(f,str) and f.strip() for f in facts)
                    or not all(isinstance(row["source"].get(k),str) and row["source"][k].strip()
                               for k in ("rights","reviewer","revision"))):
                raise ValueError("Incomplete reviewed source metadata")
            if row["language"]!="nb":
                raise ValueError("First pilot is restricted to Bokmal")
            for key in [("id",row["id"]),("group",group),("text",row["fingerprint"])]+[("fact",f) for f in facts]:
                if owners.setdefault(key,split)!=split:
                    raise ValueError("Cross-split overlap: "+key[0])
            kinds[row["kind"]]+=1
            size+=len(row["text"].encode("utf-8"))
        stats[split]={"records":len(rows),"groups":len(groups),"kinds":dict(sorted(kinds.items())),
                      "utf8_bytes":size,"sha256":split_sha}
    blockers=[]
    tr,va=stats["train"],stats["validation"]
    for actual,minimum,label in ((tr["records"],MIN_TRAIN,"train records"),
                                  (va["records"],MIN_VALIDATION,"validation records"),
                                  (tr["groups"],MIN_TRAIN_GROUPS,"train groups"),
                                  (va["groups"],MIN_VALIDATION_GROUPS,"validation groups")):
        if actual<minimum:
            blockers.append(f"{label}: {actual} < {minimum}")
    for actual,maximum,label in ((tr["utf8_bytes"],MAX_TRAIN_BYTES,"train bytes"),
                                  (va["utf8_bytes"],MAX_VALIDATION_BYTES,"validation bytes")):
        if actual>maximum:
            blockers.append(f"{label}: {actual} > {maximum}")
    return {"format":"aha-reviewed-pilot-v1","mode":"reviewed","corpus_id":corpus_id,
            "trainer_splits":stats,"ready":not blockers,"blockers":blockers}


def private_destination(out):
    path=Path(out).resolve()
    if path.exists():
        raise FileExistsError(path)
    if any((parent/".git").exists() for parent in (path,*path.parents)):
        raise ValueError("Write reviewed artifacts outside all Git worktrees")
    return path


PILOT_BATCH = {"wide-long": 8, "academy-3": 1}


def pilot(root,corpus_id,out,steps=300,seed=42,vocab=512,preset="wide-long"):
    if preset not in PILOT_BATCH:
        raise ValueError("Unknown pilot preset")
    plan=preflight(root,corpus_id)
    if not plan["ready"]:
        raise ValueError("Pilot blocked: "+"; ".join(plan["blockers"]))
    if type(steps) is not int or not 1<=steps<=2000 or type(vocab) is not int or not 259<=vocab<=1024:
        raise ValueError("Pilot limits: 1..2000 steps; vocabulary 259..1024")
    path=private_destination(out)
    path.mkdir(mode=0o700,parents=False,exist_ok=False)
    tokenizer=path/"tokenizer.json"
    fit(root,tokenizer,vocab)
    token_report=evaluate(root,tokenizer)
    # Recheck the same corpus after tokenizer fitting.
    if preflight(root,corpus_id)!=plan:
        raise ValueError("Corpus changed during preparation")
    from train import train
    report=train(root,tokenizer,path/"weights",steps=steps,batch_size=PILOT_BATCH[preset],seed=seed,
                 allow_demo=False,preset=preset)
    if report["corpus_id"]!=corpus_id or report["mode"]!="reviewed":
        raise RuntimeError("Training corpus mismatch")
    result={**plan,"status":"trained_pilot","tokenizer_validation":token_report,
            "training":report,"final_exam_run":False,"production_ready":False}
    (path/"pilot-report.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",
                                          encoding="utf-8")
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",type=Path)
    p.add_argument("corpus_id")
    p.add_argument("--run",action="store_true",help="Explicitly start local pilot training")
    p.add_argument("--out",type=Path)
    p.add_argument("--steps",type=int,default=300)
    p.add_argument("--vocab",type=int,default=512)
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--preset", choices=tuple(PILOT_BATCH), default="wide-long")
    a=p.parse_args()
    if a.run!=bool(a.out):
        p.error("--run and --out must be supplied together")
    if a.run:
        result=pilot(a.corpus,a.corpus_id,a.out,a.steps,a.seed,a.vocab,a.preset)
        # Do not print source excerpts or generated text.
        print(json.dumps({"status":result["status"],"parameters":result["training"]["parameters"],
                          "best_validation_loss":result["training"]["best_validation_loss"],
                          "production_ready":False},indent=2))
    else:
        plan = preflight(a.corpus, a.corpus_id)
        if a.preset == "academy-3":
            plan = {**plan, "preset": a.preset, "batch_size": PILOT_BATCH[a.preset]}
        print(json.dumps(plan, indent=2))


if __name__=="__main__":
    main()

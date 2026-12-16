"""FM 9.1: existing AHA content ranker with matched ablation and fresh contrast pairs."""
import argparse
from collections import Counter
import hashlib
import json
import sys
from pathlib import Path
import torch

# Tokenizer is shared in knowledge/, not alongside this experiment.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "knowledge"))
from aha_tokenizer import learn
from academy_content_ranker import prompt, train_arm, evaluate, compact, encode
from fm_reasoning_pilot import read_corpus, require

TRAIN_SHA256="b77b4d4bb4ead483250c7b1d4c4549d4d3f44f893fdd53a1d2ecc31d9e328c42"
KINDS={"return_limit","load","promise","followup"}

def read_contrast(path,commit,corpus):
    raw=Path(path).read_bytes()
    require(len(raw)<=1_000_000,"Contrast file too large")
    data=json.loads(raw)
    require(data.get("format")=="fm-aha-contrast.v1" and data.get("mode")=="synthetic-only" and data.get("sourceCommit")==commit,"Invalid contrast provenance")
    pairs=data["pairs"]
    require(len(pairs)==16 and Counter(p["kind"] for p in pairs)=={k:4 for k in KINDS},"Contrast inventory mismatch")
    require(len({p["family"] for p in pairs})==4,"Family inventory mismatch")
    existing=[t for split in corpus["splits"].values() for t in split]
    ids={t["id"] for t in existing}
    families={t["family"] for t in existing}
    passages={t["text"] for t in existing}
    pair_ids=set()
    for p in pairs:
        require(p["id"] not in pair_ids and p["family"] not in families,"Contrast family or pair overlap")
        pair_ids.add(p["id"])
        require(len(p["tasks"])==2,"Expected two contrast observations")
        a,b=p["tasks"]
        require(a["question"]==b["question"] and a["options"]==b["options"] and a["correct"]!=b["correct"],"Pair does not isolate source evidence")
        for t in (a,b):
            require(t["kind"]==p["kind"] and t["family"]==p["family"] and t["id"] not in ids and t["text"] not in passages,"Duplicate or mismatched observation")
            require(t["text"].startswith("Øvingsspiller ") and t["overlap_checks"]==[t["text"]] and t["source"] in corpus["sources"],"Invalid source")
            require(len(t["options"])==3 and len(set(t["options"]))==3 and type(t["correct"]) is int and 0<=t["correct"]<3,"Invalid options")
            ids.add(t["id"])
            passages.add(t["text"])
    return pairs,hashlib.sha256(raw).hexdigest()

def pair_metrics(result,pairs):
    by_id={r["id"]:r for r in result["rows"]}
    require(len(by_id)==2*len(pairs),"Incomplete contrast predictions")
    groups={}
    both=changed=0
    for p in pairs:
        a,b=(by_id[t["id"]] for t in p["tasks"])
        correct=bool(a["correct"] and b["correct"])
        switched=a["answer"] is not None and b["answer"] is not None and a["answer"]!=b["answer"]
        both+=correct
        changed+=switched
        bucket=groups.setdefault(p["kind"],{"pairs":0,"both_correct":0,"changed_answer":0})
        bucket["pairs"]+=1
        bucket["both_correct"]+=correct
        bucket["changed_answer"]+=switched
    return {"pairs":len(pairs),"both_correct":both,"changed_answer":changed,"by_kind":groups}

def summarize_arm(arm,pairs):
    return {**{k:v for k,v in arm.items() if k not in ("before","after")},
            **{stage:{"heldout":compact(arm[stage]["heldout"]),
                      "contrast":compact(arm[stage]["academy"]),
                      "contrast_pairs":pair_metrics(arm[stage]["academy"],pairs)}
               for stage in ("before","after")}}

def preflight(corpus,pairs):
    # Reuse the exact train-only tokenizer and the ranker's existing encoding.
    # No weights, validation selection or test-answer optimization here.
    tr=corpus["splits"]["train"]
    tok=learn([prompt(t,o) for t in tr for o in t["options"]],512)
    checks=0
    maximum=0
    all_tasks=[t for ts in corpus["splits"].values() for t in ts]+[t for p in pairs for t in p["tasks"]]
    for t in all_tasks:
        for ablate in (False,True):
            encoded,correct=encode(t,tok,ablate=ablate)
            require(len(encoded)==3 and correct==t["correct"],"Encoding changed answer inventory")
            maximum=max(maximum,max(map(len,encoded)))
            checks+=1
    for p in pairs:
        a,b=p["tasks"]
        left,_=encode(a,tok,ablate=True)
        right,_=encode(b,tok,ablate=True)
        require(left==right,"Source-free encoding must be identical within contrast pair")
        checks+=1
        require(encode(a,tok)[0]!=encode(b,tok)[0],"Evidence contrast lost during tokenization")
        checks+=1
    # Validate the metric using a known correct and a fixed-answer control.
    oracle={"rows":[{"id":t["id"],"answer":t["correct"],"correct":True} for p in pairs for t in p["tasks"]]}
    fixed={"rows":[{"id":t["id"],"answer":0,"correct":t["correct"]==0} for p in pairs for t in p["tasks"]]}
    require(pair_metrics(oracle,pairs)["both_correct"]==len(pairs),"Oracle pair count mismatch")
    require(pair_metrics(fixed,pairs)["both_correct"]==0 and pair_metrics(fixed,pairs)["changed_answer"]==0,"Fixed-answer metric mismatch")
    checks+=2
    return {"checks":checks,"tasks":len(all_tasks),"contrast_pairs":len(pairs),"max_encoded_tokens":maximum,"vocab_size":tok.vocab_size}

def run(corpus,pairs,steps,seed):
    require(type(steps) is int and 1<=steps<=1000,"Invalid steps")
    torch.set_num_threads(2)
    tr,va,te=(corpus["splits"][s] for s in ("train","validation","test"))
    contrast=[t for p in pairs for t in p["tasks"]]
    # Existing Academy architecture and loss, identical split/seed/step budget.
    # No test or contrast text is used to learn the tokenizer or choose a checkpoint.
    tok=learn([prompt(t,o) for t in tr for o in t["options"]],512)
    full,model=train_arm(tok,tr,va,te,contrast,steps,seed)
    control,_=train_arm(tok,tr,va,te,contrast,steps,seed,ablate=True)
    no_passage={"heldout":evaluate(model,tok,te,ablate=True),"contrast":evaluate(model,tok,contrast,ablate=True)}
    for result in (control["before"]["academy"],control["after"]["academy"],no_passage["contrast"]):
        m=pair_metrics(result,pairs)
        require(m["both_correct"]==0 and m["changed_answer"]==0,"Source-free control unexpectedly changed answer")
    report={"format":"aha-fm-ranker-9.1","mode":"synthetic-only","seed":seed,"steps_per_arm":steps,
            "total_gradient_updates":2*steps,"position_invariance_by_construction":True,
            "heldout_reused":True,"independent_benchmark":False,
            "full":summarize_arm(full,pairs),"source_free_control":summarize_arm(control,pairs),
            "inference_ablation":{"heldout":compact(no_passage["heldout"]),"contrast":compact(no_passage["contrast"]),
                                  "contrast_pairs":pair_metrics(no_passage["contrast"],pairs)},
            "full_rows":full,"control_rows":control,"ablation_rows":no_passage,
            "production_model":False,"live_game_connected":False}
    return report,model,tok

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus",required=True,type=Path)
    p.add_argument("--contrast",required=True,type=Path)
    p.add_argument("--source-commit",required=True)
    p.add_argument("--contrast-commit",required=True)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--steps",type=int,default=300)
    p.add_argument("--seed",type=int,required=True)
    p.add_argument("--check-only",action="store_true")
    a=p.parse_args()
    corpus,digest=read_corpus(a.corpus,a.source_commit)
    require(digest==TRAIN_SHA256,"Training corpus must match the original pilot exactly")
    pairs,contrast_digest=read_contrast(a.contrast,a.contrast_commit,corpus)
    if a.check_only:
        print("AHA_FM_PREFLIGHT "+json.dumps(preflight(corpus,pairs),sort_keys=True))
        return
    report,model,tok=run(corpus,pairs,a.steps,a.seed)
    report.update(corpus_sha256=digest,contrast_sha256=contrast_digest,sourceCommit=a.source_commit,contrastCommit=a.contrast_commit)
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    torch.save(dict(state_dict=model.state_dict(),config=model.micro.config,merges=tok.merges,
                    mode="synthetic-only",seed=a.seed,sourceCommit=a.source_commit),a.out/"fm-ranker.pt")
    print("AHA_FM_RANKER "+json.dumps({k:v for k,v in report.items() if k not in ("full_rows","control_rows","ablation_rows")},ensure_ascii=False,sort_keys=True))

if __name__=="__main__":
    main()

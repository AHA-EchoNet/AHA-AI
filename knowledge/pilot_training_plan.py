"""Plan a writing-only pilot; never relabel it as a production corpus."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import sys

from aha_tokenizer import learn, BOS, EOS, PAD
from literature_intake import write_private
from pilot_corpus_package import build_package, verify_package
from pilot_quality_audit import digest

VERSION = "4.7"
PRESETS = {"small": dict(block=64,width=64,heads=4,layers=2),
           "wide-long": dict(block=128,width=128,heads=4,layers=4)}
LIMITS = {"train": (100,10,2_000_000), "validation": (20,3,500_000)}


def config(preset="wide-long", steps=300, batch=4, seed=42, vocab=512, interval=25):
    if preset not in PRESETS:
        raise ValueError("Unknown writing pilot preset")
    for value, lo, hi in ((steps,1,2000),(batch,1,8),(seed,0,2**32-1),
                          (vocab,259,1024),(interval,1,2000)):
        if type(value) is not int or not lo <= value <= hi:
            raise ValueError("Training configuration outside CPU pilot limits")
    return dict(preset=preset, architecture=dict(PRESETS[preset]), steps=steps,
                batch_size=batch, seed=seed, requested_vocab=vocab,
                validation_interval=interval, learning_rate=0.001,
                objective="causal-next-token", initialization="random",
                context_policy="nonoverlapping-document-windows")


def tokenizer_payload(tokenizer):
    return json.dumps(tokenizer,sort_keys=True,ensure_ascii=False)+"\n"


def plan_from_verified_files(manifest, files, settings):
    """Internal helper: call only after rebuilding from original evidence."""
    if settings != config(settings["preset"],settings["steps"],settings["batch_size"],
                          settings["seed"],settings["requested_vocab"],
                          settings["validation_interval"]):
        raise ValueError("Changed training configuration")
    if manifest["format"] != "aha-private-writing-pilot-v1" or manifest["production_ready"] is not False:
        raise ValueError("Expected private writing pilot")
    rows = {s:[json.loads(line) for line in files[s+".jsonl"].splitlines()]
            for s in LIMITS}
    blockers = []
    stats = {}
    for s, (minimum,groups_min,maximum) in LIMITS.items():
        rs=rows[s]
        groups=len({r["group_id"] for r in rs})
        size=sum(len(r["text"].encode("utf-8")) for r in rs)
        if any(r["split"] != s or r["kind"] != "writing" or r["language"] != "nb" for r in rs):
            raise ValueError("Unexpected writing pilot record")
        if len(rs)<minimum: blockers.append(s+"_records_below_minimum")
        if groups<groups_min: blockers.append(s+"_groups_below_minimum")
        if size>maximum: blockers.append(s+"_bytes_above_limit")
        stats[s]=dict(records=len(rs),groups=groups,utf8_bytes=size,
                      sha256=digest(files[s+".jsonl"]))
    if blockers:
        tokenizer = None
    else:
        tok=learn((r["text"] for r in rows["train"]),settings["requested_vocab"])
        tokenizer=dict(format="aha-private-pilot-tokenizer-v1",
                       train_sha256=stats["train"]["sha256"],
                       requested_vocab_size=settings["requested_vocab"],
                       vocab_size=tok.vocab_size, special_ids=dict(pad=PAD,bos=BOS,eos=EOS),
                       merges=tok.merges)
        for s, rs in rows.items():
            lengths=[]
            for r in rs:
                ids=tok.encode(r["text"])
                if tok.decode(ids)!=r["text"]:
                    raise ValueError("Tokenizer round trip failed")
                lengths.append(len(ids)+1) # EOS target, BOS is input only
            stats[s]["target_tokens"]=sum(lengths)
            stats[s]["windows"]=sum(math.ceil(n/settings["architecture"]["block"]) for n in lengths)
    return dict(version=VERSION, format="aha-private-pilot-training-plan-v1",
                package_manifest_sha256=digest(files["manifest.json"]),
                configuration=settings, splits=stats, blockers=blockers,
                tokenizer_prepared=tokenizer is not None,
                tokenizer_sha256=digest(tokenizer_payload(tokenizer)) if tokenizer else None,
                pilot_data_thresholds_met=not blockers,
                independent_evaluation_approved=False,
                authentic_training_authorized=False, training_started=False,
                production_ready=False), tokenizer


def prepare(root,items,revisions,registry,reviewed,settings,*,today=None):
    items=list(items)
    manifest=verify_package(root,items,revisions,registry,reviewed,today=today)
    from datetime import date
    _,files=build_package(items,revisions,registry,reviewed,confirm_public_content=True,
                          today=date.fromisoformat(manifest["evaluated_on"]))
    return plan_from_verified_files(manifest,files,settings)


def main():
    from pilot_rights_registry import load_pilot
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("folder","registry","review","package"):
        p.add_argument(name,type=Path)
    p.add_argument("--private-plan",type=Path,required=True)
    p.add_argument("--private-tokenizer",type=Path)
    p.add_argument("--preset",choices=tuple(PRESETS),default="wide-long")
    p.add_argument("--steps",type=int,default=300)
    p.add_argument("--batch",type=int,default=4)
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--vocab",type=int,default=512)
    p.add_argument("--interval",type=int,default=25)
    a=p.parse_args()
    items,revisions=load_pilot(a.folder)
    registry=json.loads(a.registry.read_text(encoding="utf-8"))
    review=json.loads(a.review.read_text(encoding="utf-8"))
    plan,tok=prepare(a.package,items,revisions,registry,review,
                     config(a.preset,a.steps,a.batch,a.seed,a.vocab,a.interval))
    if a.private_tokenizer and tok is None:
        raise ValueError("Tokenizer blocked by pilot thresholds")
    write_private(a.private_plan,json.dumps(plan,sort_keys=True,indent=2)+"\n")
    if a.private_tokenizer:
        write_private(a.private_tokenizer,tokenizer_payload(tok))
    print("AHA_TRAINING_PLAN "+json.dumps({k:plan[k] for k in
          ("version","splits","blockers","tokenizer_prepared","training_started","production_ready")},sort_keys=True))


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        sys.exit("Training preflight failed: "+type(exc).__name__)

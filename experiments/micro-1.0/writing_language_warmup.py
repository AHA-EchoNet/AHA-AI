"""Compare broad synthetic language warm-up with revision-only warm-up."""
import argparse
from collections import Counter
import json
import random
import tempfile
from pathlib import Path

import torch
from writing_micro_training import Micro, BLOCK, PAD, prompt, encode, batch, loss_sum
from writing_scale_training import inventory, state_digest, scores
from aha_tokenizer import BOS, EOS, learn, checked_trainer_rows
from dialectical_language_corpus import assemble, family
from academy_writing_intake import fingerprint

FAMILIES=("demo","practice","grammar","evidence","passage")
PRE_STEPS=80
REVISION_STEPS=160


def select_language(rows,limit=48):
    if type(limit) is not int or not 1<=limit<=48:
        raise ValueError("Invalid family limit")
    if any(r.get("split")!="train" for r in rows):
        raise ValueError("Only frozen train rows allowed")
    selected={f:[] for f in FAMILIES}
    for row in sorted(rows,key=lambda r:r["id"]):
        f=family(row)
        if len(selected[f])<limit:
            selected[f].append(row)
    if not all(selected.values()):
        raise ValueError("Missing language family")
    return selected


def language_windows(text,tok):
    ids=[BOS]+tok.encode(text)+[EOS]
    # Each next-token target occurs once; windows never join different records.
    # Exclude EOS from the inputs: the last (partial) block must contain
    # exactly as many inputs as targets, even when the record is short.
    inputs, targets = ids[:-1], ids[1:]
    return [(inputs[i:i+BLOCK], targets[i:i+BLOCK])
            for i in range(0, len(targets), BLOCK)]


def optimize(model,opt,windows,steps,seed):
    if not windows or not 1<=steps<=160:
        raise ValueError("Invalid training budget")
    rng=random.Random(seed)
    tokens=0
    for _ in range(steps):
        model.train()
        selected=[rng.choice(windows) for _ in range(4)]
        x,y=batch(selected)
        count=int((y!=PAD).sum())
        opt.zero_grad(set_to_none=True)
        loss=loss_sum(model,x,y)/count
        if not torch.isfinite(loss):
            raise ValueError("Nonfinite loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
        opt.step()
        tokens+=count
    return tokens


def run(seed=42,pre_steps=PRE_STEPS,revision_steps=REVISION_STEPS):
    if not 1<=pre_steps<=PRE_STEPS or not 1<=revision_steps<=REVISION_STEPS:
        raise ValueError("Invalid fixed budget")
    torch.set_num_threads(2)
    _,train,fresh,examined=inventory()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)/"language"
        assemble(root)
        cid,mode,rows,train_sha=checked_trainer_rows(root/"corpus","train")
        if mode!="demo":
            raise ValueError("Synthetic language corpus required")
        selected=select_language(rows)
    language=[r for f in FAMILIES for r in selected[f]]
    # Shared vocabulary for both arms; only training texts, never development tasks.
    tok=learn([r["text"] for r in language]+
              [part for r in train for part in (prompt(r)," "+r["after"])],512)
    broad=[w for r in language for w in language_windows(r["text"],tok)]
    control=[w for r in train for w in language_windows(r["after"],tok)]
    revisions=[encode(r,tok) for r in train]
    arms={}
    models={}
    for name,pre in (("revision_only",control),("broad_language",broad)):
        torch.manual_seed(seed)
        model=Micro(tok.vocab_size,block=BLOCK,width=64,heads=4,layers=2)
        initial=state_digest(model)
        opt=torch.optim.AdamW(model.parameters(),lr=.001)
        pre_tokens=optimize(model,opt,pre,pre_steps,seed)
        warm=state_digest(model)
        # Reset optimizer consistently at the specialization boundary.
        opt=torch.optim.AdamW(model.parameters(),lr=.001)
        revision_tokens=optimize(model,opt,revisions,revision_steps,seed+1)
        final=state_digest(model)
        if initial==warm or warm==final:
            raise RuntimeError("No parameter update")
        arms[name]=dict(initial_sha256=initial,warm_sha256=warm,final_sha256=final,
                        warmup_target_tokens=pre_tokens,revision_target_tokens=revision_tokens,
                        fresh=scores(model,tok,fresh,train),
                        examined=scores(model,tok,examined,train))
        models[name]=model
    if arms["revision_only"]["initial_sha256"]!=arms["broad_language"]["initial_sha256"]:
        raise RuntimeError("Initial weights differ")
    return dict(format="aha-writing-language-warmup-3.6",mode="synthetic-only",
                seed=seed,language_corpus_id=cid,language_train_sha256=train_sha,
                language_selected_sha256=fingerprint(language),
                language_families={f:len(selected[f]) for f in FAMILIES},
                revision_train_sha256=fingerprint(train),fresh_sha256=fingerprint(fresh),
                examined_sha256=fingerprint(examined),revision_examples=len(train),
                vocabulary=tok.vocab_size,tokenizer_sha256=fingerprint(tok.merges),
                pre_steps=pre_steps,revision_steps=revision_steps,
                matched_initial_weights=True,matched_update_count=True,
                matched_token_budget=False,arms=arms,
                independent_evaluation=False,authentic_training_started=False,
                production_ready=False),models,tok


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--allow-demo",action="store_true",required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    report,models,tok=run()
    args.out.mkdir(parents=True,exist_ok=False)
    for name,model in models.items():
        path=args.out/(name+".pt")
        torch.save(dict(config=model.config,state_dict=model.state_dict(),
                        merges=tok.merges,mode="synthetic-only"),path)
        restored=torch.load(path,map_location="cpu",weights_only=True)
        clone=Micro(**restored["config"])
        clone.load_state_dict(restored["state_dict"],strict=True)
        if state_digest(clone)!=report["arms"][name]["final_sha256"]:
            raise RuntimeError("Checkpoint reload failed")
        report["arms"][name]["checkpoint_reload_verified"]=True
    (args.out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    summary={k:v for k,v in report.items() if k!="arms"}
    summary["arms"]={name:{**{k:v for k,v in arm.items() if k not in ("fresh","examined")},
                          "fresh":arm["fresh"]["prediction"],
                          "diagnostics":arm["fresh"]["diagnostics"]}
                     for name,arm in report["arms"].items()}
    print("AHA_WRITING_LANGUAGE "+json.dumps(summary,sort_keys=True))
    for name,arm in report["arms"].items():
        for row in arm["fresh"]["generation"]["rows"]:
            print("AHA_WRITING_LANGUAGE_SAMPLE "+json.dumps(dict(arm=name,**row),ensure_ascii=False))


if __name__=="__main__":
    main()

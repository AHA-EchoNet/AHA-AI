"""Synthetic fixed-token capacity comparison; reused development probes."""
import argparse
import hashlib
import json
from pathlib import Path
import torch
from writing_scale_training import inventory, fit_arm, scores, state_digest
from writing_micro_training import Micro, tokenizer_for, STEPS
from academy_writing_intake import fingerprint

def run(seed=42, steps=STEPS):
    if type(steps) is not int or not 1 <= steps <= STEPS:
        raise ValueError("Invalid step budget")
    torch.set_num_threads(2)
    small, train, fresh, examined = inventory()
    tok = tokenizer_for(small)
    arms, models = {}, {}
    for name, width, layers in (("base",64,2),("large",128,4)):
        model, info = fit_arm(train,tok,seed,steps,width=width,layers=layers)
        info.update(parameters=sum(p.numel() for p in model.parameters()),
                    fresh=scores(model,tok,fresh,train),
                    examined=scores(model,tok,examined,train))
        arms[name], models[name] = info, model
    if len({a["target_tokens_processed"] for a in arms.values()}) != 1:
        raise RuntimeError("Unequal token exposure")
    return dict(format="aha-writing-capacity-3.9",seed=seed,steps=steps,
                tokenizer_sha256=fingerprint(tok.merges),fresh_sha256=fingerprint(fresh),
                examined_sha256=fingerprint(examined),arms=arms,
                matched_target_token_count=True,matched_initial_weights=False,
                independent_evaluation=False,authentic_training_started=False,
                production_ready=False),models,tok

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--allow-demo",action="store_true",required=True)
    p.add_argument("--seed",type=int,choices=(42,73),default=42)
    p.add_argument("--steps",type=int,default=STEPS)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if a.out.exists():
        raise FileExistsError(a.out)
    report,models,tok=run(a.seed,a.steps)
    a.out.mkdir(parents=True,exist_ok=False)
    for name,model in models.items():
        path=a.out/(name+".pt")
        torch.save(dict(config=model.config,state_dict=model.state_dict(),merges=tok.merges,
                        mode="synthetic-only"),path)
        saved=torch.load(path,map_location="cpu",weights_only=True)
        clone=Micro(**saved["config"])
        clone.load_state_dict(saved["state_dict"],strict=True)
        if state_digest(clone)!=report["arms"][name]["final_sha256"]:
            raise RuntimeError("Reload mismatch")
        report["arms"][name]["checkpoint_sha256"]=hashlib.sha256(path.read_bytes()).hexdigest()
        report["arms"][name]["checkpoint_reload_verified"]=True
    (a.out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print("AHA_WRITING_CAPACITY "+json.dumps(report,ensure_ascii=False))

if __name__=="__main__":
    main()

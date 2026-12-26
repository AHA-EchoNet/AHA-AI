"""Private synthetic-only writing pilot runner. Never accepts archive inputs."""
import argparse
import hashlib
import io
import json
import math
import os
from pathlib import Path
import random
import sys

import torch
from train import Micro, windows, batch, total_loss, evaluate
from aha_tokenizer import Tokenizer, PAD
from library_readiness import private_destination
from pilot_training_plan import config, plan_from_verified_files, tokenizer_payload

VERSION = "4.8"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2)+"\n").encode()


def synthetic_files():
    manifest = dict(format="aha-private-writing-pilot-v1", production_ready=False,
                    fixture="academy-4.8-synthetic-only")
    files = {"manifest.json":json_bytes(manifest).decode()}
    for s,n,g in (("train",100,10),("validation",20,3)):
        rows = [dict(id=f"{s}-{i}",group_id=f"{s}-{i%g}",split=s,kind="writing",
                     language="nb",text=f"Fiktiv {s}øvelse nummer {i}. Vi leser en oppdiktet tekst.")
                for i in range(n)]
        files[s+".jsonl"] = "".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in rows)
    return manifest,files


def private_write(path, raw):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())


def snapshot(model):
    return {k:v.detach().clone() for k,v in model.state_dict().items()}


def run(out, settings, *, stop_after=None, resume=None, resume_sha=None):
    """Only generated synthetic fixture; checkpoint identity is externally pinned."""
    manifest,files=synthetic_files()
    plan,metadata=plan_from_verified_files(manifest,files,settings)
    return _run_verified(out, settings, plan, metadata, files, stop_after=stop_after,
                         resume=resume, resume_sha=resume_sha)


def _run_verified(out, settings, plan, metadata, files, *, handoff=None,
                  stop_after=None, resume=None, resume_sha=None):
    """Internal shared engine. Authentic callers must replay original evidence."""
    if (resume is None)!=(resume_sha is None):
        raise ValueError("Resume requires checkpoint and its expected SHA-256")
    if not plan["pilot_data_thresholds_met"] or metadata is None:
        raise ValueError("Pilot thresholds not met")
    if plan["configuration"] != settings:
        raise ValueError("Plan configuration mismatch")
    if any(sha(files[s+".jsonl"].encode()) != plan["splits"][s]["sha256"]
           for s in ("train","validation")):
        raise ValueError("Dataset binding mismatch")
    if sha(tokenizer_payload(metadata).encode()) != plan["tokenizer_sha256"]:
        raise ValueError("Tokenizer binding mismatch")
    mode = "synthetic-only" if handoff is None else "authentic-private-pilot"
    tok=Tokenizer(metadata["merges"])
    binding=dict(version=VERSION, mode=mode, plan_sha256=sha(json_bytes(plan)),
                 tokenizer_sha256=sha(tokenizer_payload(metadata).encode()),
                 torch_version=str(torch.__version__), device="cpu", threads=2)
    if handoff is not None:
        if set(files) != {"train.jsonl", "validation.jsonl"}:
            raise ValueError("Unexpected authentic trainer inputs")
        binding["handoff_sha256"] = sha(json_bytes(handoff))
    torch.set_num_threads(2)
    torch.manual_seed(settings["seed"])
    rng=random.Random(settings["seed"])
    model=Micro(tok.vocab_size,**settings["architecture"])
    optimizer=torch.optim.AdamW(model.parameters(),lr=settings["learning_rate"])
    tr,va=[windows((json.loads(x)["text"] for x in files[s+".jsonl"].splitlines()),
                   tok,settings["architecture"]["block"]) for s in ("train","validation")]
    size=settings["batch_size"]
    initial,n=evaluate(model,va,size)
    history=[dict(step=0,validation_loss=initial)]
    best=snapshot(model)
    best_step=0
    best_loss=initial
    start=0
    tokens=0
    losses=[]
    if resume is not None:
        path=Path(resume)
        if path.is_symlink() or not path.is_file():
            raise ValueError("Expected trusted local checkpoint")
        raw=path.read_bytes()
        if sha(raw)!=resume_sha:
            raise ValueError("Checkpoint digest mismatch")
        ck=torch.load(io.BytesIO(raw),map_location="cpu",weights_only=True)
        if ck["binding"]!=binding or ck["config"]!=model.config:
            raise ValueError("Checkpoint configuration mismatch")
        start=ck["step"]
        history=ck["history"]
        losses=ck["losses"]
        if (type(start) is not int or not 0<=start<settings["steps"]
                or len(losses)!=start or [r["step"] for r in losses]!=list(range(1,start+1))
                or not history or history[0]["step"]!=0
                or any(not math.isfinite(r["validation_loss"]) for r in history)
                or any(not math.isfinite(r["loss"]) for r in losses)):
            raise ValueError("Invalid checkpoint history")
        model.load_state_dict(ck["model"],strict=True)
        optimizer.load_state_dict(ck["optimizer"])
        rng.setstate(ck["python_rng"])
        torch.set_rng_state(ck["torch_rng"])
        best=ck["best_model"]
        best_step=ck["best_step"]
        best_loss=ck["best_loss"]
        tokens=ck["tokens_processed"]
    end=settings["steps"] if stop_after is None else stop_after
    if type(end) is not int or not start<end<=settings["steps"]:
        raise ValueError("Invalid stop step")
    root=private_destination(out)
    if not root.parent.is_dir():
        raise ValueError("Existing private parent required")
    root.mkdir(mode=0o700,exist_ok=False)
    private_write(root/"plan.json",json_bytes(plan))
    private_write(root/"tokenizer.json",tokenizer_payload(metadata).encode())
    if handoff is not None:
        private_write(root/"handoff.json",json_bytes(handoff))
    for step in range(start+1,end+1):
        model.train()
        x,y=batch([rng.choice(tr) for _ in range(size)])
        count=int((y!=PAD).sum())
        optimizer.zero_grad(set_to_none=True)
        loss=total_loss(model,x,y)/count
        if not torch.isfinite(loss):
            raise ValueError("Nonfinite training loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.0,error_if_nonfinite=True)
        optimizer.step()
        tokens+=count
        losses.append(dict(step=step,loss=float(loss.detach()),tokens=count))
        # A manual pause must not introduce a new validation selection point.
        if step%settings["validation_interval"]==0 or step==settings["steps"]:
            value,count=evaluate(model,va,size)
            if count!=n or not math.isfinite(value):
                raise ValueError("Invalid validation measurement")
            history.append(dict(step=step,validation_loss=value))
            if value<best_loss:
                best_loss,best_step,best=value,step,snapshot(model)
        if step%settings["validation_interval"]==0 or step==end:
            ck=dict(binding=binding,config=model.config,step=step,model=snapshot(model),
                    optimizer=optimizer.state_dict(),python_rng=rng.getstate(),
                    torch_rng=torch.get_rng_state(),best_model=best,best_step=best_step,
                    best_loss=best_loss,tokens_processed=tokens,history=history,losses=losses)
            buf=io.BytesIO()
            torch.save(ck,buf)
            raw=buf.getvalue()
            name=f"checkpoint-{step:04d}.pt"
            private_write(root/name,raw)
            private_write(root/(name+".sha256"),(sha(raw)+"\n").encode("ascii"))
    report=dict(version=VERSION,mode=mode,binding=binding,
                configuration=settings, dataset_sha256={k:plan["splits"][k]["sha256"] for k in ("train","validation")},
                completed_steps=end,planned_steps=settings["steps"],resumed_from=start,
                status="complete" if end==settings["steps"] else "paused",
                parameters=sum(p.numel() for p in model.parameters()),tokens_processed=tokens,
                validation_tokens=n,history=history,training_losses=losses,
                best_validation_step=best_step,best_validation_loss=best_loss,
                checkpoint=name,checkpoint_sha256=sha(raw),
                authentic_training_started=handoff is not None,production_ready=False)
    private_write(root/"report.json",json_bytes(report))
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--synthetic-only",action="store_true",required=True)
    p.add_argument("--steps",type=int,default=10)
    p.add_argument("--stop-after",type=int)
    p.add_argument("--interval",type=int,default=2)
    p.add_argument("--resume",type=Path)
    p.add_argument("--resume-sha")
    a=p.parse_args()
    report=run(a.out,config(preset="small",steps=a.steps,batch=2,vocab=280,interval=a.interval),
               stop_after=a.stop_after,resume=a.resume,resume_sha=a.resume_sha)
    print("AHA_PRIVATE_RUN "+json.dumps({k:report[k] for k in
          ("status","mode","completed_steps","best_validation_loss","checkpoint_sha256",
           "authentic_training_started","production_ready")},sort_keys=True))


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        sys.exit("Private pilot run failed: "+type(exc).__name__)

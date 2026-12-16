"""FM 10.2: export the real trained research classifier as data-only float32 weights."""
import argparse
import base64
import hashlib
import json
import math
import struct
from pathlib import Path
import torch
import fm_promise_calibration as prior
from fm_promise_ood import read_exam,normalize_season
from fm_consultation import require

SOURCE="9ccec38ee72acfe50ff98f91ee3bb9138a6ebb37"
EXAM="cf2b9c21e4f147dd89d6e92b488f30375681ceae"
SHAPES=((12,48),(48,32),(32,4))
NAMES=("layers.0","layers.2","layers.4")
PARAMETERS=2324

def export(checkpoint,corpus,exam,out):
    torch.set_num_threads(2)
    c,digest,checks=prior.load(corpus,SOURCE)
    o,exam_digest,exam_checks=read_exam(exam,EXAM,c,digest,SOURCE)
    require(len(o["rows"])==5021,"Unexpected OOD inventory")
    p=Path(checkpoint)
    require(p.stat().st_size<=1000000,"Oversized checkpoint")
    saved=torch.load(p,map_location="cpu",weights_only=True)
    require(saved["sourceCommit"]==SOURCE and saved["mode"]=="synthetic-only" and saved["arm"]=="relations" and tuple(saved["labels"])==prior.LABELS,"Unexpected model")
    model=prior.PromiseClassifier(12)
    model.load_state_dict(saved["state_dict"],strict=True);model.eval()
    state=model.state_dict();weights=[]
    for name,(inputs,outputs) in zip(NAMES,SHAPES):
        w,b=state[name+".weight"],state[name+".bias"]
        require(tuple(w.shape)==(outputs,inputs) and tuple(b.shape)==(outputs,),"Wrong layer shape")
        weights+=w.flatten().tolist()+b.flatten().tolist()
    require(len(weights)==PARAMETERS and all(math.isfinite(w) and abs(w)<=100 for w in weights),"Invalid weights")
    binary=struct.pack("<"+"f"*len(weights),*weights)
    portable={"format":"aha-fm-promise-portable.v1","mode":"synthetic-only","sourceCommit":SOURCE,
              "arm":"relations","seed":42,"steps":240,"labels":list(prior.LABELS),"architecture":[12,48,32,4],
              "encoding":"float32-le-base64","weights":base64.b64encode(binary).decode("ascii"),"parameters":PARAMETERS}
    # Export and compare exactly the checkpoint just reproduced by pinned training.
    # Neither OOD examples nor test labels influence the training or checkpoint.
    tasks=prior.flatten(c["splits"]["test"])+o["rows"]
    require(len(tasks)==5165,"Unexpected parity inventory")
    result=[]
    with torch.no_grad():
        for start in range(0,len(tasks),256):
            batch=tasks[start:start+256]
            x=torch.tensor([prior.facts_vector(normalize_season(t["facts"]),"relations") for t in batch],dtype=torch.float32)
            z=model(x);probs=z.softmax(1);confidence,answer=probs.max(1)
            for task,row,conf,index in zip(batch,z,confidence,answer):
                result.append({"id":task["id"],"facts":task["facts"],"engineStatus":task["label"],
                               "prediction":prior.LABELS[int(index)],"confidence":float(conf),"logits":row.tolist()})
    out.mkdir(parents=True,exist_ok=False)
    text=json.dumps(portable,separators=(",",":"),allow_nan=False)
    require(len(text)<=24000,"Portable model exceeds browser limit")
    (out/"portable-model.json").write_text(text,encoding="utf-8")
    (out/"parity.json").write_text(json.dumps({"format":"aha-fm-portable-parity.v1","rows":result},separators=(",",":"),allow_nan=False),encoding="utf-8")
    report={"parameters":len(weights),"weight_bytes":len(binary),"portable_bytes":len(text.encode("utf-8")),
            "weights_sha256":hashlib.sha256(binary).hexdigest(),"model_sha256":hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "sourceCommit":SOURCE,"examCommit":EXAM,"corpus_sha256":digest,"exam_sha256":exam_digest,
            "original_test_tasks":144,"ood_tasks":5021,"parity_tasks":len(result),
            "python_correct":sum(r["prediction"]==r["engineStatus"] for r in result),
            "original_test_correct":sum(r["prediction"]==r["engineStatus"] for r in result[:144]),
            "ood_correct":sum(r["prediction"]==r["engineStatus"] for r in result[144:]),
            "source_checks":checks,"exam_checks":exam_checks,"synthetic_only":True,"production_model":False}
    (out/"report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("AHA_FM_PORTABLE "+json.dumps(report,sort_keys=True))
    # Compact data-only chunks allow exact model handoff after parity verification.
    # No user data, credentials or live-save values are logged.
    encoded=base64.b64encode(text.encode("utf-8")).decode("ascii")
    chunks=[encoded[i:i+2048] for i in range(0,len(encoded),2048)]
    for i,chunk in enumerate(chunks):
        print(f"AHA_FM_PORTABLE_CHUNK {i+1}/{len(chunks)} {chunk}")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkpoint",required=True,type=Path);p.add_argument("--corpus",required=True,type=Path)
    p.add_argument("--exam",required=True,type=Path);p.add_argument("--out",required=True,type=Path)
    a=p.parse_args();export(a.checkpoint,a.corpus,a.exam,a.out)

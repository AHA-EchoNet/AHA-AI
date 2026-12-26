"""FM 9.5: audit frozen training protocol on genuinely unseen numerical states."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import torch
import fm_promise_calibration as original

LABELS=original.LABELS
FIELDS=original.FIELDS

def require(ok,message):
    if not ok:raise ValueError(message)

def key(facts):
    return tuple(facts[k] for k in FIELDS)

def read_exam(path,commit,prior,prior_digest,prior_commit):
    raw=Path(path).read_bytes()
    require(len(raw)<12_000_000,"Oversize exam")
    data=json.loads(raw)
    require(data.get("format")=="fm-aha-promise-ood.v1" and data.get("mode")=="synthetic-only","Wrong exam type")
    require(data.get("sourceCommit")==commit and data.get("priorSha256")==prior_digest and data.get("priorSourceCommit")==prior_commit,"Provenance mismatch")
    seen={key(t["facts"]) for pairs in prior["splits"].values() for t in original.flatten(pairs)}
    rows=data["rows"];ids=set();vectors=set();counts=Counter();checks=0
    expected=set()
    for opened in (1,7,33,78):
        for gap in (0,1,4):
            for matches in range(4):
                maximum=0 if matches==0 else 120 if matches==1 else 149
                for minutes in range(maximum+1):
                    expected.add((30,3,minutes,matches,opened,opened+gap))
    require(len(expected)==5064,"Unexpected grid")
    require(data["enumerated"]==len(expected) and data["excluded"]==len(expected&seen),"Exclusion count mismatch")
    require(data["engineChecks"]==6*len(rows),"Engine check count mismatch")
    for t in rows:
        f=t["facts"];v=key(f)
        require(t["id"] not in ids and v not in vectors and v not in seen and v in expected,"Duplicate or previously seen numerical vector");checks+=1
        require(t["label"] in LABELS and original.exact_status(f)==t["label"],"Engine label mismatch");checks+=1
        require(original.reconstruct(t["observations"])==(f["observedMinutes"],f["observedMatches"]),"Observation aggregate mismatch");checks+=1
        require(t["seasonGap"]==f["asOfSeason"]-f["openedSeason"] and t["group"]==("original_opening_season" if f["openedSeason"]==1 else "new_opening_season"),"Slice mismatch");checks+=1
        require(t["boundary"]==(abs(f["observedMinutes"]-30)<=1 or f["observedMatches"]==0),"Boundary mismatch");checks+=1
        original.facts_vector(f,"raw");original.facts_vector(f,"relations");checks+=2
        ids.add(t["id"]);vectors.add(v);counts[t["label"]]+=1
    require(vectors==expected-seen and dict(counts)==data["counts"],"Incomplete exam")
    return data,hashlib.sha256(raw).hexdigest(),checks

def normalize_season(f):
    # Season identity is irrelevant to the existing promise contract.
    # Preserve only whether the promise's opening season has elapsed.
    return {**f,"openedSeason":1,"asOfSeason":1+int(f["asOfSeason"]>f["openedSeason"])}

@torch.no_grad()
def predict(model,rows,arm,normalized=False):
    model.eval();predictions=[]
    for start in range(0,len(rows),256):
        batch=rows[start:start+256]
        x=torch.tensor([original.facts_vector(normalize_season(t["facts"]) if normalized else t["facts"],arm) for t in batch],dtype=torch.float32)
        z=model(x)
        require(bool(torch.isfinite(z).all()),"Nonfinite scores")
        confidence,answers=z.softmax(1).max(1)
        predictions.extend({"id":t["id"],"label":t["label"],"prediction":LABELS[int(a)],"confidence":float(p),
                            "correct":LABELS[int(a)]==t["label"]}
                           for t,a,p in zip(batch,answers,confidence))
    return predictions

def metrics(rows,predictions,threshold):
    require(len(rows)==len(predictions),"Prediction inventory mismatch")
    require(all(t["id"]==p["id"] for t,p in zip(rows,predictions)),"Prediction identity mismatch")
    slices={
        "all":lambda t:True,
        "original_opening_season":lambda t:t["group"]=="original_opening_season",
        "new_opening_season":lambda t:t["group"]=="new_opening_season",
        "boundary":lambda t:t["boundary"],
        "large_minutes":lambda t:t["facts"]["observedMinutes"]>35,
        "multi_season_gap":lambda t:t["seasonGap"]==4,
        **{k:(lambda t,k=k:t["label"]==k) for k in LABELS}}
    report={}
    for name,include in slices.items():
        group=[p for t,p in zip(rows,predictions) if include(t)]
        kept=[p for p in group if p["confidence"]>=threshold]
        correct=sum(p["correct"] for p in kept)
        report[name]={"tasks":len(group),"answered":len(kept),"correct":correct,
                      "errors":len(kept)-correct,"coverage":len(kept)/len(group) if group else None,
                      "selective_accuracy":correct/len(kept) if kept else None}
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus",type=Path,required=True);p.add_argument("--source-commit",required=True)
    p.add_argument("--exam",type=Path,required=True);p.add_argument("--exam-commit",required=True)
    p.add_argument("--arm",choices=original.ARMS,required=True);p.add_argument("--seed",type=int,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();torch.set_num_threads(2)
    prior,prior_digest,prior_checks=original.load(a.corpus,a.source_commit)
    exam,exam_digest,checks=read_exam(a.exam,a.exam_commit,prior,prior_digest,a.source_commit)
    tr,va,te=(prior["splits"][s] for s in ("train","validation","test"))
    # Reproduce the fixed 9.4 training protocol; no new exam data used for fitting,
    # choosing the checkpoint, or calibrating the abstention threshold.
    model,selected,history=original.fit(tr,va,a.arm,a.seed,240)
    val,_=original.predictions(model,va,a.arm)
    threshold,calibration=original.calibrate(val,va)
    known,_=original.predictions(model,te,a.arm)
    rows=exam["rows"]
    direct=predict(model,rows,a.arm)
    normalized=predict(model,rows,a.arm,normalized=True)
    for t in rows:
        require(original.exact_status(normalize_season(t["facts"]))==t["label"],"Normalization changed engine truth")
    oracle=[{"id":t["id"],"label":t["label"],"prediction":original.exact_status(t["facts"]),"confidence":1.0,
             "correct":original.exact_status(t["facts"])==t["label"]} for t in rows]
    report={"format":"aha-fm-promise-ood-9.5","mode":"synthetic-only","arm":a.arm,"seed":a.seed,
            "sourceCommit":a.source_commit,"examCommit":a.exam_commit,"prior_sha256":prior_digest,"exam_sha256":exam_digest,
            "gradient_updates":240,"selected_step":selected,"prior_checks":prior_checks,"exam_checks":checks,
            "enumerated":exam["enumerated"],"excluded":exam["excluded"],"novel_vectors":len(rows),
            "engine_checks":exam["engineChecks"],"threshold":threshold,"validation_calibration":calibration,
            "prior_heldout":original.metrics(known,te),"direct":metrics(rows,direct,0.0),
            "direct_calibrated":metrics(rows,direct,threshold),"relative_season":metrics(rows,normalized,0.0),
            "relative_season_calibrated":metrics(rows,normalized,threshold),"exact_engine":metrics(rows,oracle,0.0),
            "direct_rows":direct,"normalized_rows":normalized,"history":history,
            "no_exam_training":True,"independent_benchmark":False,"production_model":False,"engine_authoritative":True}
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    torch.save({"state_dict":model.state_dict(),"arm":a.arm,"seed":a.seed,"threshold":threshold,
                "mode":"synthetic-only","sourceCommit":a.source_commit},a.out/"fm-promise-ood-reproduction.pt")
    brief={k:v for k,v in report.items() if k not in ("history","direct_rows","normalized_rows")}
    print("AHA_FM_PROMISE_OOD "+json.dumps(brief,sort_keys=True))

if __name__=="__main__":main()

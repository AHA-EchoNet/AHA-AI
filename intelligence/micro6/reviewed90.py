"""Local reviewed yes/no experiment. Return aggregate metrics only."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
from places import normalize
from train_places import prepare

FLAGS = ("editorial","sources","rights","privacy","overlap")


def ready(root, review):
    revision = subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()
    if revision != review["revision"]:
        raise ValueError("review revision mismatch")
    approvals,pairs = review["approvals"],review["pairs"]
    if set(approvals)!=set(pairs) or not pairs:
        raise ValueError("review coverage")
    missing = Counter()
    for a in approvals.values():
        if a.get("split") not in ("train","test"):
            raise ValueError("invalid split")
        for k in FLAGS:
            if a.get(k) is not True:
                missing[k]+=1
        if not isinstance(a.get("reviewer"),str) or not a["reviewer"].strip():
            missing["reviewer"]+=1
    if missing:
        return None,dict(status="blocked",items=len(pairs),missing=dict(missing))
    banks,_ = prepare(root,revision,approvals,pairs)
    result = {}
    for split,bank in banks.items():
        questions = [normalize(pairs[k][q]) for k in sorted(pairs)
                     if approvals[k]["split"]==split for q in ("yes","no")]
        rows = []
        for (text,label),question in zip(bank,questions,strict=True):
            if not text.endswith(" "+question):
                raise ValueError("question mismatch")
            rows.append((question,text[:-len(question)-1],label))
        result[split] = rows
    return result,dict(status="ready",items=len(pairs))


def run(root,review,frozen):
    data,report = ready(root,review)
    if data is None:
        return report
    from hybrid90 import scores,encoders
    import numpy as np
    y = np.array([r[2] for r in data["test"]])
    report["questions"] = len(y)
    for k,logits in scores(data["train"],data["test"],encoders(frozen)).items():
        # Closed yes/no benchmark. An exact tie gets no credit.
        hit = logits[np.arange(len(y)),y]>logits[np.arange(len(y)),1-y]
        report[k] = dict(correct=int(hit.sum()),pairs=int(hit.reshape(-1,2).all(1).sum()))
    return report


if __name__=="__main__":
    print(json.dumps(run(sys.argv[1],json.loads(Path(sys.argv[2]).read_text()),Path(sys.argv[3]))))

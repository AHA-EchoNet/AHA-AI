"""Paired active/passive transfer experiment with frozen Micro checkpoints."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from causal73 import TRAIN, TEST, rows, observe, fit, measure


def bank(words, novel=False):
    for s,q,y in rows(words):
        x,_,_,z = s.strip(". ").lower().split()
        if novel:
            active = f"{x} utløste {z}"
            passive = f"{z} ble utløst av {x}"
        else:
            active = f"{x} forårsaket {z}"
            passive = f"{z} ble forårsaket av {x}"
        yield active.capitalize()+". "+q, passive.capitalize()+". "+q, y


def metrics(pred, truth):
    a,b = pred
    return dict(active=measure(a,truth), passive=measure(b,truth),
                agree=int((a==b).sum()), both=int(((a==truth)&(b==truth)).sum()),
                all_eight=int((pred==truth).reshape(2,-1,4).all(axis=(0,2)).sum()))


def run(root):
    from aha_tokenizer import load
    from reference72 import read_weights
    here = Path(__file__).parent
    file = root/"tok.json"
    if hashlib.sha256(file.read_bytes()).hexdigest()!=json.loads((here/"lengths71.json").read_text())["tokenizer"]:
        raise ValueError("tokenizer")
    tok,_ = load(file)
    train = list(bank(TRAIN))
    test = list(bank(TEST))+list(bank(TEST,True))
    y = np.array([r[2] for r in train])
    truth = np.array([r[2] for r in test])
    n = len(train)
    result = dict(train=2*n,test=2*len(test),seeds={})
    for seed, info in json.loads((here/"results72.json").read_text())["seeds"].items():
        w = read_weights(root/seed/"micro-best.pt",info["sha256"])
        X, base = map(np.array,zip(*(observe(tok,w,r[i]) for i in range(2) for r in train+test)))
        X = X.reshape(2,n+len(test),-1)
        model = fit(np.vstack(X[:,:n]),np.tile(y,2))
        predictions = dict(original=base.reshape(2,-1)[:,n:], trained=model(X[:,n:]))
        scores = dict(training=metrics(model(X[:,:n]),y))
        for name, idx in zip(("known_verb","new_verb"),np.array_split(np.arange(len(test)),2)):
            scores[name] = {k:metrics(v[:,idx],truth[idx]) for k,v in predictions.items()}
        result["seeds"][seed] = scores
    return result


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),indent=2))

"""Frozen Micro probes on synthetic direct causal edges only."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from scipy.special import log_softmax

TRAIN = "regnet flommen vinden bølgen lyset varmen lyden skjelvet signalet bråket isen kulden strømmen fallet brannen røyken".split()
TEST = "trykket smellet dampen bevegelsen raset skaden alarmen stansen".split()


def rows(words):
    for i, a in enumerate(words):
        for step in (1, 2):
            b = words[(i+step) % len(words)]
            for u, v in ((a,b),(b,a)):
                q = f"Førte {u} til {v}?"
                for x, y in ((a,b),(b,a)):
                    yield f"{x.capitalize()} førte til {y}. ", q, x == u


def measure(pred, truth):
    hit = (pred == truth).reshape(-1,2)
    return dict(correct=int(hit.sum()), yes=int(pred.sum()),
                flips=int((pred[::2] != pred[1::2]).sum()),
                both=int(hit.all(1).sum()), complete=int(hit.reshape(-1,4).all(1).sum()))


def fit(X, y):
    mean = X.mean(0)
    scale = X.std(0).clip(1e-8)
    z = (X-mean)/scale
    coef = np.linalg.solve(z.T @ z + np.eye(z.shape[1]), z.T @ (2*y.astype(float)-1))
    return lambda data: ((data-mean)/scale @ coef) > 0


def observe(tok, w, text):
    from reference72 import forward, study
    scores = []
    pos = w[1].reshape(128,128)
    for seq, start in study.encode(tok,text):
        h = forward(w,pos,seq[:-1],features=True)
        logits = h[start-1:] @ w[0].reshape(512,128).T
        lp = log_softmax(logits,axis=-1)
        scores.append(lp[np.arange(len(lp)),seq[start:]].mean())
        if len(scores)==1:
            feature = h[start-1].copy()
    if not np.isfinite(scores).all() or scores[0]==scores[1]:
        raise ValueError("invalid comparison")
    return feature, scores[0]>scores[1]


def run(root):
    from aha_tokenizer import load
    from reference72 import read_weights
    here = Path(__file__).parent
    file = root/"tok.json"
    if hashlib.sha256(file.read_bytes()).hexdigest()!=json.loads((here/"lengths71.json").read_text())["tokenizer"]:
        raise ValueError("tokenizer")
    tok,_ = load(file)
    train, test = list(rows(TRAIN)), list(rows(TEST))
    n = len(train)
    labels = np.array([y for _,_,y in train+test])
    result = dict(train=n,test=len(test),seeds={})
    for seed, info in json.loads((here/"results72.json").read_text())["seeds"].items():
        w = read_weights(root/seed/"micro-best.pt",info["sha256"])
        X, base = map(np.array,zip(*(observe(tok,w,s+q) for s,q,_ in train+test)))
        probe = fit(X[:n],labels[:n])
        control = np.array([observe(tok,w,q)[0] for _,q,_ in test[::2]])
        result["seeds"][seed] = dict(
            original=measure(base[n:],labels[n:]),
            probe_train=measure(probe(X[:n]),labels[:n]),
            probe_test=measure(probe(X[n:]),labels[n:]),
            question_only=measure(probe(control).repeat(2),labels[n:]))
    return result


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),indent=2))

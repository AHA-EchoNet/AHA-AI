"""CPU experiment: update the final LayerNorm scale on a private copy."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from scipy.special import softmax
from verify81 import TRAIN, TEST, FORMS, NEW, bank, measure

EXTRA = [
    ("X forårsaket Y","X forårsaket ikke Y","Y kom etter X"),
    ("Y var et resultat av X","Y var ikke et resultat av X","X inntraff før Y"),
    ("X lå bak Y","X lå ikke bak Y","Y fulgte kort tid etter X"),
    ("X forklarer Y","X forklarer ikke Y","X og Y inntraff samtidig"),
]


def step(a,b,y,g,W):
    left,right = a*g,b*g
    X = np.hstack((left,right,left*right))
    p = softmax(X@W,axis=1)
    d = (p-np.eye(3)[y])/len(y)
    l,r,t = np.split(d@W.T,3,axis=1)
    return -np.log(p[np.arange(len(y)),y]).mean(), (l*a+r*b+2*t*a*b*g).sum(0), X.T@d


def train(a,b,y,g0,tune):
    g = g0.copy()
    W = np.zeros((3*len(g),3))
    for _ in range(200):
        loss,dg,dW = step(a,b,y,g,W)
        W -= .04*dW
        if tune:
            g -= .02*dg
    return g,W


def evaluate(encode,g0,forms,tune):
    rows = list(bank(TRAIN,forms))
    n = len(rows)
    rows.extend(bank(TEST,NEW))
    def vectors(i):
        X = np.stack([encode(r[i]) for r in rows]).astype(float)
        return (X-X[:n].mean(0))/X[:n].std(0).clip(1e-6)
    a,b = vectors(0),vectors(1)
    y = np.array([r[2] for r in rows])
    g,W = train(a[:n],b[:n],y[:n],g0,tune)
    pred = (np.hstack((a*g,b*g,a*b*g*g))@W).argmax(1)
    temporal = np.array(["inntraff etter" in s for _,s,_ in rows[n:]])
    return dict(train=n,delta=float(np.linalg.norm(g-g0)),
                temporal=int((pred[n:][temporal]==2).sum()),**measure(y[n:],pred[n:]))


def run(root):
    from aha_tokenizer import load
    from reference72 import read_weights,forward,study
    from context72 import positions
    here = Path(__file__).parent
    file = root/"tok.json"
    if hashlib.sha256(file.read_bytes()).hexdigest()!=json.loads((here/"lengths71.json").read_text())["tokenizer"]:
        raise ValueError("tokenizer")
    tok,_ = load(file)
    results = {}
    for seed,info in json.loads((here/"results72.json").read_text())["seeds"].items():
        w = read_weights(root/seed/"micro-best.pt",info["sha256"])
        pos = w[1].reshape(128,128)[positions(128,256)]
        g0 = w[50].astype(float)
        unit = w[:50]+[np.ones_like(w[50]),np.zeros_like(w[51])]
        @lru_cache(None)
        def encode(text):
            seq,start = study.encode(tok,text)[0]
            h = forward(unit,pos,seq[:start],features=True)
            if text.startswith("Lederen"):
                np.testing.assert_allclose(h*w[50]+w[51],forward(w,pos,seq[:start],features=True))
            return h.mean(0)
        results[seed] = dict(base=evaluate(encode,g0,FORMS,False),
                             expanded=evaluate(encode,g0,FORMS+EXTRA,False),
                             tuned=evaluate(encode,g0,FORMS+EXTRA,True))
    return results


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),allow_nan=False))

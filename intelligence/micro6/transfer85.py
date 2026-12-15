"""Compare representations and training data on new Norwegian short passages."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from contrast83 import TRAIN, FORMS, EXTRA, bank, fit_pair, measure
from prose85 import TRAINING, FRESH, rows


def batches():
    base = list(bank(TRAIN,FORMS+EXTRA))
    prose = list(rows(TRAINING))
    test = list(rows(FRESH))
    for key,train in (("base",base),("augmented",base+prose),("prose",prose)):
        yield key,train,test


def compare(encode):
    out = {}
    for key,train,test in batches():
        n = len(train)
        data = train+test
        def matrix(i):
            h = np.stack([encode(row[i]) for row in data]).astype(float)
            return (h-h[:n].mean(0))/h[:n].std(0).clip(1e-6)
        y = np.array([r[2] for r in data])
        pred = fit_pair(matrix(0),matrix(1),y[:n],n,0)
        out[key] = measure(y[n:],pred)
    return out


def lexical():
    out = {}
    for key,train,test in batches():
        n = len(train)
        data = train+test
        def kernel(i):
            sets = [{s[j:j+3] for j in range(len(s)-2)}
                    for s in (r[i].casefold() for r in data)]
            vocab = sorted(set.union(*sets[:n]))
            X = np.array([[g in s for g in vocab] for s in sets],float)
            X -= X[:n].mean(0)
            X /= np.linalg.norm(X,axis=1,keepdims=True).clip(1e-8)
            return X@X[:n].T
        a,b = kernel(0),kernel(1)
        K = a+b+a*b
        y = np.array([r[2] for r in data])
        W = np.linalg.solve(K[:n]+.01*np.eye(n),np.eye(3)[y[:n]])
        out[key] = measure(y[n:],(K[n:]@W).argmax(1))
    return out


def run(root):
    from aha_tokenizer import load
    from reference72 import read_weights,forward,study
    from context72 import positions
    here = Path(__file__).parent
    file = root/"tok.json"
    if hashlib.sha256(file.read_bytes()).hexdigest()!=json.loads((here/"lengths71.json").read_text())["tokenizer"]:
        raise ValueError("tokenizer")
    tok,_ = load(file)
    results = {"trigrams":lexical()}
    for seed,info in json.loads((here/"results72.json").read_text())["seeds"].items():
        w = read_weights(root/seed/"micro-best.pt",info["sha256"])
        pos = w[1].reshape(128,128)[positions(128,256)]
        unit = w[:50]+[np.ones_like(w[50]),np.zeros_like(w[51])]
        @lru_cache(None)
        def encode(text):
            seq,start = study.encode(tok,text)[0]
            h = forward(unit,pos,seq[:start],features=True)
            if text.startswith("Lederen"):
                np.testing.assert_allclose(h*w[50]+w[51],forward(w,pos,seq[:start],features=True))
            return h.mean(0)
        results[seed] = compare(encode)
    return results


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),allow_nan=False))

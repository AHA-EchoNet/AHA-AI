"""Post-hoc topic-wise diagnostics across three hand-written collections."""
from functools import lru_cache
import hashlib
from pathlib import Path
import sys
from contrast83 import fit_pair
import json
import numpy as np
from passages84 import CASES, hand
from prose85 import TRAINING, FRESH, rows
from verify81 import measure


def topics():
    return [list(rows([r])) for r in TRAINING+FRESH]+[
        list(hand())[i:i+6] for i in range(0,len(CASES)*6,6)]


def predict(train,test,kind):
    data = train+test
    n = len(train)
    def gram(i):
        sets = [{s[j:j+3] for j in range(len(s)-2)}
                for s in (r[i].casefold() for r in data)]
        vocab = sorted(set.union(*sets[:n]))
        X = np.array([[g in s for g in vocab] for s in sets],float)
        X -= X[:n].mean(0)
        X /= np.linalg.norm(X,axis=1,keepdims=True).clip(1e-8)
        return X@X[:n].T
    if kind=="length":
        X = np.array([[len(a),len(b),len(b.split()),b.count(".")] for a,b,_ in data],float)
        X = (X-X[:n].mean(0))/X[:n].std(0).clip(1e-8)
        K = (1+X@X[:n].T/4)**2
    else:
        a,b = gram(0),gram(1)
        K = {"joint":a+b+a*b,"excerpt":b,"claim":a}[kind]
    y = np.array([r[2] for r in train])
    W = np.linalg.solve(K[:n]+.01*np.eye(n),np.eye(3)[y])
    return (K[n:]@W).argmax(1)


def run():
    groups = topics()
    results = {}
    for kind in ("length","claim","excerpt","joint"):
        pred = []
        for i,test in enumerate(groups):
            train = sum(groups[:i]+groups[i+1:],[])
            pred.extend(predict(train,test,kind))
        y = np.array([r[2] for r in sum(groups,[])])
        results[kind] = measure(y,np.array(pred))
    return results



def neural(encode):
    groups = topics()
    predictions = []
    for i,test in enumerate(groups):
        train = sum(groups[:i]+groups[i+1:],[])
        n = len(train)
        def vectors(j):
            X = np.stack([encode(row[j]) for row in train+test]).astype(float)
            return (X-X[:n].mean(0))/X[:n].std(0).clip(1e-6)
        predictions.extend(fit_pair(vectors(0),vectors(1),np.array([r[2] for r in train]),n,0))
    return measure(np.array([r[2] for r in sum(groups,[])]),np.array(predictions))


def audit(root):
    from aha_tokenizer import load
    from reference72 import read_weights,forward,study
    from context72 import positions
    here = Path(__file__).parent
    file = root/"tok.json"
    if hashlib.sha256(file.read_bytes()).hexdigest()!=json.loads((here/"lengths71.json").read_text())["tokenizer"]:
        raise ValueError("tokenizer")
    tok,_ = load(file)
    results = run()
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
        results[seed] = neural(encode)
    return results


if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1])),allow_nan=False))

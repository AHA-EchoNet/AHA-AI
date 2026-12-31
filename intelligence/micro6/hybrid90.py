"""Topic-separated evidence comparison. Three surface forms and one unseen form."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from scipy.sparse import csr_matrix
from passages84 import CASES
from prose85 import TRAINING, FRESH
from verify81 import measure

FORMS = (
    ("Førte {x} til {y}?", "Stemmer det at {x} ikke førte til {y}?"),
    ("Var {x} årsaken til {y}?", "Er det riktig at {x} ikke var årsaken til {y}?"),
    ("Skyldtes {y} {x}?", "Stemmer det at {y} ikke skyldtes {x}?"),
    ("Oppstod {y} på grunn av {x}?", "Er det sant at {y} oppstod av andre grunner enn {x}?"),
)


def samples(topic,forms):
    intro,x,y,*facts = topic
    for form in forms:
        for label,fact in enumerate(facts):
            for flip,template in enumerate(FORMS[form]):
                yield template.format(x=x,y=y), (intro+" "+fact).strip(), 2 if label==2 else label^flip


def topics():
    return TRAINING+FRESH+[("",*row) for row in CASES]


def matrix(texts,n,encode=None):
    if encode:
        X = np.stack([encode(s) for s in texts]).astype(float)
        X -= X[:n].mean(0)
        X /= np.linalg.norm(X,axis=1,keepdims=True).clip(1e-9)
        return X@X[:n].T
    grams = [{s[i:i+3] for i in range(len(s)-2)} for s in map(str.casefold,texts)]
    vocab = {k:j for j,k in enumerate(sorted(set.union(*grams[:n])))}
    indices = [sorted(vocab[k] for k in row if k in vocab) for row in grams]
    flat = sum(indices,[])
    X = csr_matrix((np.ones(len(flat)),flat,np.cumsum([0]+list(map(len,indices)))),
                   shape=(len(texts),len(vocab)))
    K = (X@X.T).toarray()
    mu = K[:,:n].mean(1)
    K += mu[:n].mean()-mu[:,None]-mu[None,:]
    norm = np.sqrt(K.diagonal().clip(1e-16))
    return K[:,:n]/norm[:,None]/norm[None,:n]


def scores(train,test,encoders):
    n = len(train)
    labels = np.eye(3)[[r[2] for r in train]]
    def joint(encoder):
        a,b = [matrix([row[i] for row in train+test],n,encoder) for i in (0,1)]
        return a+b+a*b
    lexical = joint(None)
    neural = np.mean([joint(e) for e in encoders],axis=0)
    def predict(K):
        weights = np.linalg.solve(K[:n]+.01*np.eye(n),labels)
        return K[n:]@weights
    return dict(lexical=predict(lexical),neural=predict(neural),
                hybrid=predict((lexical+neural)/2))


def encoders(root):
    from aha_tokenizer import load
    from reference72 import read_weights,forward,study
    from context72 import positions
    here = Path(__file__).parent
    file = root/"tok.json"
    if hashlib.sha256(file.read_bytes()).hexdigest()!=json.loads((here/"lengths71.json").read_text())["tokenizer"]:
        raise ValueError("tokenizer")
    tok,_ = load(file)
    def make(w):
        pos = w[1].reshape(128,128)[positions(128,256)]
        unit = w[:50]+[np.ones_like(w[50]),np.zeros_like(w[51])]
        @lru_cache(None)
        def encode(text):
            seq,start = study.encode(tok,text)[0]
            return forward(unit,pos,seq[:start],features=True).mean(0)
        return encode
    return [make(read_weights(root/seed/"micro-best.pt",info["sha256"]))
            for seed,info in json.loads((here/"results72.json").read_text())["seeds"].items()]


def evaluate(models):
    groups = topics()
    folds = []
    for i,topic in enumerate(groups):
        train = [row for t in groups[:i]+groups[i+1:] for row in samples(t,range(3))]
        test = list(samples(topic,range(4)))
        folds.append(scores(train,test,models))
    results = {}
    y = np.array([r[2] for t in groups for r in samples(t,[0])])
    for method in folds[0]:
        pred = np.stack([f[method].argmax(1) for f in folds]).reshape(len(groups),4,6)
        results[method] = dict(forms=[measure(y,pred[:,j].flatten()) for j in range(4)],
            consistent=int((pred==pred[:,:1]).all(1).sum()),
            all_correct=int((pred==y.reshape(-1,1,6)).all(1).sum()))
    return results


if __name__=="__main__":
    print(json.dumps(evaluate(encoders(Path(sys.argv[1]))),allow_nan=False))

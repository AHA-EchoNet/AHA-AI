"""Compare a reported claim with a supplied fictional excerpt."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from source80 import TRAIN, TEST

LABELS = ["support","contradiction","insufficient"]
FORMS = [
    ("X utløste Y","X utløste ikke Y","X kan ha utløst Y"),
    ("Y skyldtes X","Y skyldtes ikke X","Y skyldtes kanskje X"),
    ("X førte til Y","X førte ikke til Y","X og Y ble undersøkt"),
    ("Y ble forårsaket av X","Y ble ikke forårsaket av X","Årsaken til Y er ukjent"),
]
NEW = [
    ("X var årsaken til Y","X som årsak til Y ble utelukket","X er en mulig årsak til Y"),
    ("Y kom som følge av X","Y var ikke en følge av X","Y inntraff etter X"),
]


def bank(topics,forms):
    for pair in topics:
        x,y = pair.split()
        for i,group in enumerate(forms):
            for source,template in enumerate(group):
                fact = template.replace("X",x).replace("Y",y).capitalize()+"."
                extra = "Flere forklaringer ble vurdert."
                paragraph = " ".join([fact,extra] if i%2 else [extra,fact])
                for polarity in range(2):
                    neg = " ikke" if polarity else ""
                    claim = f"Lederen sier at rapporten viser at {x}{neg} forårsaket {y}."
                    yield claim,paragraph,2 if source==2 else source^polarity


def measure(y,p):
    m = np.zeros((3,3),int)
    np.add.at(m,(y,p),1)
    decisive = (y.reshape(-1,2) != 2).all(1)
    both = (y==p).reshape(-1,2).all(1)
    return dict(correct=int(m.trace()),pairs=int((y==p).reshape(-1,2).all(1).sum()),
                decisive_pairs=int(both[decisive].sum()),matrix=m.tolist())


def evaluate(encode):
    groups = [list(bank(TRAIN,FORMS)),list(bank(TEST,FORMS)),list(bank(TEST,NEW))]
    n,m,_ = map(len,groups)
    data = sum(groups,[])
    y = np.array([r[2] for r in data])
    def vectors(index):
        X = np.stack([encode(row[index]) for row in data]).astype(float)
        X -= X[:n].mean(0)
        return X/np.linalg.norm(X,axis=1,keepdims=True).clip(1e-9)
    a,b = vectors(0),vectors(1)
    A,B = a@a[:n].T,b@b[:n].T
    out = {}
    for key,K in (("excerpt",B),("joint",A+B+A*B)):
        pred = (K@np.linalg.solve(K[:n]+0.01*np.eye(n),np.eye(3)[y[:n]])).argmax(1)
        out[key] = dict(topic=measure(y[n:n+m],pred[n:n+m]),novel=measure(y[n+m:],pred[n+m:]))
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
    def grams(s):
        return {s[i:i+3].casefold() for i in range(len(s)-2)}
    vocab = sorted(set().union(*(grams(t) for a,b,_ in bank(TRAIN,FORMS) for t in (a,b))))
    def lexical(s):
        g = grams(s)
        return np.array([t in g for t in vocab])
    results = dict(labels=LABELS,trigrams=evaluate(lexical))
    for seed,info in json.loads((here/"results72.json").read_text())["seeds"].items():
        w = read_weights(root/seed/"micro-best.pt",info["sha256"])
        pos = w[1].reshape(128,128)[positions(128,256)]
        @lru_cache(None)
        def encode(text):
            seq,start = study.encode(tok,text)[0]
            return forward(w,pos,seq[:start],features=True).mean(0)
        results[seed] = evaluate(encode)
    return results


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),ensure_ascii=False))

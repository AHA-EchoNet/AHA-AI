"""Three-way frozen-state probe with an optional conservative evidence veto."""
import hashlib
import json
from pathlib import Path
import sys
from passage77 import inspect

LABELS = ("yes","no","unknown")
NEW = "tørken avlingen kulda frostskaden stormen strømbruddet lekkasjen oversvømmelsen".split()


def bank(words,verb):
    for i,x in enumerate(words):
        for step in (1,2):
            y = words[(i+step)%len(words)]
            for neg in (False,True):
                text = f"{x.capitalize()} {verb}{' ikke' if neg else ''} {y}."
                yield text,x,y,int(neg)
                if step==1:
                    yield text,y,x,2


def gate(text,x,y,pred):
    evidence = inspect(text,x,y)
    if evidence["evidence"] and evidence["status"]==LABELS[pred]:
        return pred
    return 2


def fit(X,y):
    import numpy as np
    mean = X.mean(0)
    scale = X.std(0).clip(1e-8)
    z = (X-mean)/scale
    W = np.linalg.solve(z.T@z+np.eye(z.shape[1]),z.T@np.eye(3)[y])
    return lambda data: ((data-mean)/scale@W).argmax(1)


def report(data,preds):
    counts = [[0]*3 for _ in LABELS]
    for (_,_,_,label),p in zip(data,preds,strict=True):
        counts[label][p]+=1
    return dict(matrix=counts,correct=sum(counts[i][i] for i in range(3)))


def run(root):
    import numpy as np
    from aha_tokenizer import load
    from causal73 import observe, TRAIN
    from reference72 import read_weights
    here = Path(__file__).parent
    file = root/"tok.json"
    if hashlib.sha256(file.read_bytes()).hexdigest()!=json.loads((here/"lengths71.json").read_text())["tokenizer"]:
        raise ValueError("tokenizer")
    tok,_ = load(file)
    train = list(bank(TRAIN,"forårsaket"))+list(bank(TRAIN,"utløste"))
    test = list(bank(NEW,"skapte"))
    n = len(train)
    result = dict(train=n,test=len(test),labels=LABELS,seeds={})
    rules = [inspect(s,x,y)["status"] for s,x,y,_ in test]
    result["rules"] = report(test,[LABELS.index(r) if r in LABELS else 2 for r in rules])
    for seed,info in json.loads((here/"results72.json").read_text())["seeds"].items():
        w = read_weights(root/seed/"micro-best.pt",info["sha256"])
        X,base = map(np.array,zip(*(observe(tok,w,f"{s} Førte {x} til {y}?")
                                    for s,x,y,_ in train+test)))
        model = fit(X[:n],[r[3] for r in train])
        pred = model(X[n:])
        safe = [gate(s,x,y,p) for (s,x,y,_),p in zip(test,pred)]
        result["seeds"][seed] = dict(binary=report(test,(~base[n:]).astype(int)),
            probe=report(test,pred),veto=report(test,safe))
    return result


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),indent=2))

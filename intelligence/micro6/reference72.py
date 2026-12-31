"""Inference only. Fixed storage layout of the three pinned Micro demo files."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile
import numpy as np
from scipy.special import ndtr, softmax, log_softmax
from context72 import positions
from pilot70 import draft
from editorial import scan
from places import pieces, fields
from semantic import study


def read_weights(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError("checkpoint hash")
    with zipfile.ZipFile(path) as z:
        if z.read("micro-best/byteorder") != b"little":
            raise ValueError("byte order")
        return [np.frombuffer(z.read(f"micro-best/data/{i}"),dtype="<f4") for i in range(52)]


def forward(w, pos, ids, *, features=False, residual=False):
    if not 0 < len(ids) <= len(pos):
        raise ValueError("context")
    tok = w[0].reshape(512,128)
    x = tok[ids] + pos[:len(ids)]
    def norm(a,i):
        b = a-a.mean(-1,keepdims=True)
        return b/np.sqrt((b*b).mean(-1,keepdims=True)+1e-5)*w[i]+w[i+1]
    def linear(a,i):
        return a @ w[i].reshape(-1,a.shape[-1]).T + w[i+1]
    mask = np.triu(np.full((len(ids),len(ids)),-np.inf,dtype=np.float32),1)
    for i in range(2,50,12):
        q,k,v = linear(norm(x,i+8),i).reshape(-1,3,4,32).transpose(1,2,0,3)
        a = softmax(q @ k.transpose(0,2,1)/np.sqrt(32.)+mask,axis=-1)
        x = x + linear((a @ v).transpose(1,0,2).reshape(-1,128),i+2)
        b = linear(norm(x,i+10),i+4)
        x = x + linear(b*ndtr(b),i+6)
    if residual:
        return x
    hidden = norm(x,50)
    return hidden if features else hidden @ tok.T


def evaluate(root, frozen):
    from aha_tokenizer import load
    tokfile = frozen/"tok.json"
    lengths = json.loads(Path(__file__).with_name("lengths71.json").read_text())
    if hashlib.sha256(tokfile.read_bytes()).hexdigest()!=lengths["tokenizer"]:
        raise ValueError("tokenizer")
    tok,_ = load(tokfile)
    review = draft(root)
    questions = []
    for row in scan(root):
        key = row["id"]
        if key not in review["pairs"]:
            continue
        pair = review["pairs"][key]
        doc = json.loads((root/row["path"]).read_text())
        text = list(pieces(fields(doc)[pair["field"]]))[pair["index"]]
        for y,q in enumerate(("yes","no")):
            options = study.encode(tok,text+" "+pair[q])
            if max(len(s)-1 for s,_ in options)!=lengths["items"][key]["original"][y]:
                raise ValueError("tokenization")
            questions.append((review["approvals"][key]["split"],y,options))
            if review["approvals"][key]["split"]=="test":
                questions.append(("control",y,study.encode(tok,pair[q])))
    results = {}
    for seed in (42,43,44):
        sha = json.loads((frozen/f"result-{seed}.json").read_text())["sha256"]
        w = read_weights(frozen/str(seed)/"micro-best.pt",sha)
        old = w[1].reshape(128,128)
        new = old[positions(128,256)]
        for n in (1,64,127,128):
            ids = list(range(n))
            np.testing.assert_array_equal(forward(w,old,ids),forward(w,new,ids))
        if not np.isfinite(forward(w,new,list(range(256)))).all():
            raise ValueError("nonfinite")
        hits = {"train":[], "test":[], "control":[]}
        yes = dict.fromkeys(hits,0)
        unchanged = 0
        for split,y,options in questions:
            scores = []
            short = max(len(s)-1 for s,_ in options)<=128
            for seq,start in options:
                logits = forward(w,new,seq[:-1])
                if short:
                    np.testing.assert_array_equal(logits,forward(w,old,seq[:-1]))
                lp = log_softmax(logits[start-1:],axis=-1)
                scores.append(lp[np.arange(len(lp)),seq[start:]].mean())
            if not np.isfinite(scores).all():
                raise ValueError("nonfinite scores")
            unchanged += short and split!="control"
            yes[split] += int(scores[0]>scores[1])
            hits[split].append(int(scores[y]>scores[1-y]))
        results[seed] = dict(sha256=sha, unchanged=unchanged,
             banks={k:dict(n=len(v),yes=yes[k],correct=sum(v),pairs=sum(a*b for a,b in zip(v[::2],v[1::2])))
                    for k,v in hits.items()})
    return dict(revision=review["revision"],training=False,backend="numpy",seeds=results)


if __name__=="__main__":
    print(json.dumps(evaluate(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))

"""CPU experiment: update the final LayerNorm scale on a private copy."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from scipy.special import softmax
from verify81 import TRAIN, TEST, FORMS, NEW, bank, measure
from negate82 import EXTRA, train

TOPICS = ["billettprisen publikumsnedgangen","premieren køen","festivalen trafikkøkningen",
          "utstillingen besøksrekorden","konserten tilstrømmingen","omvisningen interessen"]
HELD = [
    ("Det var X som utløste Y","Det var ikke X som utløste Y","X fant sted før Y"),
    ("Y oppstod på grunn av X","Y oppstod ikke på grunn av X","Y kan ha sammenheng med X"),
    ("X var grunnen til Y","X ble utelukket som forklaring på Y","Y ble registrert etter X"),
    ("Y kom av X","Y hadde andre årsaker enn X","Det er uklart om X utløste Y"),
]


def features(encode):
    data = list(bank(TRAIN,FORMS+EXTRA))
    n = len(data)
    data += list(bank(TOPICS,HELD))
    def matrix(i):
        x = np.stack([encode(row[i]) for row in data]).astype(float)
        return (x-x[:n].mean(0))/x[:n].std(0).clip(1e-6)
    return matrix(0),matrix(1),np.array([r[2] for r in data]),n


def gradient(a,b,y,params,penalty):
    U,V,H = params
    x,z = np.tanh(a@U),np.tanh(b@V)
    interaction = (x*z).sum(1)/4
    logits = np.column_stack((interaction,-interaction,z@H))
    p = softmax(logits,axis=1)
    loss = -np.log(p[np.arange(len(y)),y]).mean()
    d = (p-np.eye(3)[y])/len(y)
    ds = (d[:,0]-d[:,1])[:,None]/4
    dx = ds*z
    dz = ds*x+d[:,2,None]*H
    # Opposite claims should have opposite projections during training.
    residual = x[::2]+x[1::2]
    loss += penalty*np.mean(residual**2)
    dx += 2*penalty*np.repeat(residual,2,axis=0)/residual.size
    return loss,(a.T@(dx*(1-x*x)),b.T@(dz*(1-z*z)),z.T@d[:,2]),logits


def fit_pair(a,b,y,n,penalty):
    rng = np.random.default_rng(83)
    params = [rng.normal(0,.04,(a.shape[1],16)) for _ in range(2)]+[np.zeros(16)]
    for _ in range(300):
        _,grads,_ = gradient(a[:n],b[:n],y[:n],params,penalty)
        for param,d in zip(params,grads):
            param -= .06*d
    U,V,H = params
    z = np.tanh(b[n:]@V)
    score = (np.tanh(a[n:]@U)*z).sum(1)/4
    return np.column_stack((score,-score,z@H)).argmax(1)


def evaluate(encode,g0):
    a,b,y,n = features(encode)
    g,W = train(a[:n],b[:n],y[:n],g0,True)
    baseline = (np.hstack((a*g,b*g,a*b*g*g))[n:]@W).argmax(1)
    return dict(previous=measure(y[n:],baseline),
                interaction=measure(y[n:],fit_pair(a,b,y,n,0)),
                paired=measure(y[n:],fit_pair(a,b,y,n,1)))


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
        results[seed] = evaluate(encode,g0)
    return results


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),allow_nan=False))

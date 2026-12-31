"""Joint gradient updates of final feed-forward bias and normalization scale."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from scipy.special import softmax
from contrast83 import TRAIN, FORMS, EXTRA, TOPICS, HELD, bank, measure, gradient
from passages84 import hand


def pool(raw,offsets,delta):
    v = raw+delta
    v -= v.mean(1,keepdims=True)
    inv = 1/np.sqrt((v*v).mean(1,keepdims=True)+1e-5)
    h = v*inv
    lengths = np.diff(offsets)
    means = np.add.reduceat(h,offsets[:-1],axis=0)/lengths[:,None]

    def backward(d):
        r = np.repeat(d/lengths[:,None],lengths,axis=0)
        return ((r-r.mean(1,keepdims=True)-h*(r*h).mean(1,keepdims=True))*inv).sum(0)
    return means,backward


def classify(a,b,params,y=None,weight=1.):
    U,V,H = params
    x,z = np.tanh(a@U),np.tanh(b@V)
    s = (x*z).sum(1)/4
    logits = np.column_stack((s,-s,z@H))
    if y is None:
        return logits.argmax(1)
    p = softmax(logits,axis=1)
    weights = np.where(y==2,weight,1.)
    weights /= weights.sum()
    loss = -np.log(p[np.arange(len(y)),y])@weights
    d = (p-np.eye(3)[y])*weights[:,None]
    ds = (d[:,0]-d[:,1])[:,None]/4
    dx = ds*z*(1-x*x)
    dz = (ds*x+d[:,2,None]*H)*(1-z*z)
    return loss,(a.T@dx,b.T@dz,z.T@d[:,2]),dx@U.T,dz@V.T


def evaluate(encode,g0):
    train = list(bank(TRAIN,FORMS+EXTRA))
    n = len(train)
    rows = train+list(bank(TOPICS,HELD))+list(hand())
    y = np.array([r[2] for r in rows])
    texts = {}
    ix = np.array([[texts.setdefault(s,len(texts)) for s in r[:2]] for r in rows])
    count = ix[:n].max()+1
    raw = [encode(s) for s in texts]
    offsets = np.cumsum([0]+list(map(len,raw)))
    raw = np.vstack(raw)
    zero = np.zeros_like(g0)
    initial,_ = pool(raw,offsets,zero)
    center = initial[ix[:n]].mean(0)
    scale = initial[ix[:n]].std(0).clip(1e-6)
    def inputs(h,idx):
        return ((h[idx]-center)/scale).transpose(1,0,2)
    a,b = inputs(initial,ix[:n])
    rng = np.random.default_rng(83)
    params = [rng.normal(0,.04,(128,16)) for _ in range(2)]+[np.zeros(16)]
    for _ in range(300):
        _,grads,_ = gradient(a,b,y[:n],params,0)
        for p,d in zip(params,grads):
            p -= .06*d
    results = {}
    for key,tune,weight in [("head",False,1.),("joint",True,1.),("cautious",True,2.)]:
        P = [p.copy() for p in params]
        delta,g = zero.copy(),g0.copy()
        for _ in range(20):
            h,back = pool(raw[:offsets[count]],offsets[:count+1],delta)
            left,right = inputs(h,ix[:n])
            ratio = g/g0
            _,grads,da,db = classify(left*ratio,right*ratio,P,y[:n],weight)
            for p,d in zip(P,grads):
                p -= .06*d
            if tune:
                dh = np.zeros_like(h)
                np.add.at(dh,ix[:n],np.stack((da,db),axis=1)*ratio/scale)
                delta -= .005*back(dh)
                g -= .005*(da*left+db*right).sum(0)/g0
        h,_ = pool(raw,offsets,delta)
        left,right = inputs(h,ix[n:])
        pred = classify(left*(g/g0),right*(g/g0),P)
        results[key] = dict(bias_delta=float(np.linalg.norm(delta)),
            scale_delta=float(np.linalg.norm(g-g0)),
            templates=measure(y[n:-36],pred[:-36]),manual=measure(y[-36:],pred[-36:]))
    return results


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
        def encode(text):
            seq,start = study.encode(tok,text)[0]
            return forward(w,pos,seq[:start],residual=True)
        results[seed] = evaluate(encode,g0)
    return results


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),allow_nan=False))

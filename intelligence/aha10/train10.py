import os
import sys
import random
import time
from pathlib import Path
import numpy as np
from dialogue import VOCAB,batch


def save(model,root,step):
    tmp = root/"tmp.npz"
    np.savez(tmp,**model.p,vocab_order=VOCAB,step=step)
    os.replace(tmp,root/f"step{step}.npz")


def train(root,steps=1200,resume=None,focus=False,multi=False,init=None):
    root.mkdir(exist_ok=True,parents=True)
    from chat10 import load
    model = (init or load)(resume)
    rng = random.Random(102 if multi else 101 if resume else 100)
    print("parameters",sum(p.size for p in model.p.values()),flush=True)
    m = {k:np.zeros_like(v) for k,v in model.p.items()}
    v = {k:np.zeros_like(x) for k,x in model.p.items()}
    start = time.time()
    losses = []
    for i in range(1,steps+1):
        loss,g = model.forward(*batch(rng,12,focus,multi))
        losses.append(float(loss))
        norm = np.sqrt(sum((x*x).sum() for x in g.values()))
        if not np.isfinite(norm+loss):
            raise ValueError("nonfinite")
        lr = (.00025 if multi else .00045 if resume else .0009)*min(1,i/60)*min(1,.2+2*(1-i/steps))
        for k,p in model.p.items():
            grad = g[k]/max(1,norm)
            m[k] *= .9
            m[k] += .1*grad
            v[k] *= .98
            v[k] += .02*grad*grad
            p -= lr*(m[k]/(1-.9**i)/(np.sqrt(v[k]/(1-.98**i))+1e-8)+.01*p)
        if i%50==0 or i==steps:
            print(i,round(float(np.mean(losses)),5),round(time.time()-start,1),flush=True)
            losses.clear()
        if i in (100,300,600,900,steps) or i%500==0:
            save(model,root,i)


if __name__=="__main__":
    if len(sys.argv)==4 and sys.argv[3]=="--multi":
        train(Path(sys.argv[1]),1200,sys.argv[2],True,True)
    elif len(sys.argv)==4 and sys.argv[3]=="--focus":
        train(Path(sys.argv[1]),1600,sys.argv[2],True)
    elif len(sys.argv)==3:
        train(Path(sys.argv[1]),3600,sys.argv[2])
    else:
        train(Path(sys.argv[1]))

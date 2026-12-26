"""Small character-level neural language model. NumPy only; train from private corpus JSON."""
import argparse, json, math
from pathlib import Path
import numpy as np

ALPHABET = " abcdefghijklmnopqrstuvwxyzæøå.,?!-0123456789"
K, E, H = 32, 12, 64
N = len(ALPHABET)
IDS = {c:i for i,c in enumerate(ALPHABET)}
def encode(t):
    return np.array([IDS.get(c,0) for c in t.lower()], dtype=np.int32)

def arrays(docs):
    x,y=[],[]
    for t in docs:
        ids=encode(t)
        padded=np.pad(ids,(K,0))
        x.append(np.lib.stride_tricks.sliding_window_view(padded,K)[:-1].copy())
        y.append(ids)
    return np.concatenate(x),np.concatenate(y)

def init(rng):
    return [rng.normal(0,.12,(N,E)).astype('f'),rng.normal(0,1/math.sqrt(K*E),(K*E,H)).astype('f'),np.zeros(H,'f'),rng.normal(0,1/math.sqrt(H),(H,N)).astype('f'),np.zeros(N,'f')]

def forward(a,x):
    emb,w,b,v,c=a
    z=emb[x].reshape(len(x),K*E)
    h=np.tanh(z@w+b)
    logits=h@v+c
    logits-=logits.max(axis=1,keepdims=True)
    p=np.exp(logits); p/=p.sum(axis=1,keepdims=True)
    return z,h,p

def grad(a,x,y):
    z,h,p=forward(a,x)
    loss=-np.log(p[np.arange(len(y)),y]).mean()
    p[np.arange(len(y)),y]-=1
    p/=len(y)
    dz=(p@a[3].T)*(1-h*h)
    g=np.zeros_like(a[0]); np.add.at(g,x,(dz@a[1].T).reshape(len(x),K,E))
    return loss,[g,z.T@dz,dz.sum(0),h.T@p,p.sum(0)]

def evaluate(a,x,y):
    n=0; loss=0.; hits=0
    for i in range(0,len(y),1024):
        yy=y[i:i+1024]; p=forward(a,x[i:i+1024])[2]
        loss+=float(-np.log2(np.maximum(p[np.arange(len(yy)),yy],1e-30)).sum())
        hits+=int((p.argmax(1)==yy).sum());n+=len(yy)
    return dict(characters=n,bits=round(loss/n,6),accuracy=round(hits/n,6))

def baseline(tx,ty,x,y,order):
    # Interpolated additive-smoothed character n-gram, fit exclusively on optimization split.
    counts=np.bincount(ty,minlength=N).astype(float)+.1
    p=np.broadcast_to(counts/counts.sum(),(len(y),N)).copy()
    for k in range(1,order):
        code=lambda x:sum(x[:,-j].astype(np.int64)*N**(j-1) for j in range(1,k+1))
        keys=code(tx)
        table=np.bincount(keys*N+ty,minlength=N**(k+1)).reshape(-1,N)
        selected=table[code(x)]
        p=(selected+8*p)/(selected.sum(1,keepdims=True)+8)
    return dict(characters=len(y),bits=round(float(-np.log2(p[np.arange(len(y)),y]).mean()),6),accuracy=round(float((p.argmax(1)==y).mean()),6))

def train(corpus,steps):
    docs,test,meta=corpus["docs"],corpus["test"],corpus["meta"]
    rng=np.random.default_rng(160)
    order=rng.permutation(len(docs)); cut=max(1,len(docs)//20)
    valid=[docs[i] for i in order[:cut]]
    train=[docs[i] for i in order[cut:]]
    tx,ty=arrays(train); vx,vy=arrays(valid); xx,yy=arrays(test)
    a=init(rng); m=[np.zeros_like(q) for q in a]; v=[q.copy() for q in m]
    initial=evaluate(a,vx,vy); best=initial["bits"]; best_a=[q.copy() for q in a]; best_step=0; trace=[]
    for step in range(1,steps+1):
        ids=rng.integers(0,len(ty),128); loss,gs=grad(a,tx[ids],ty[ids])
        for j,g in enumerate(gs):
            m[j]=.9*m[j]+.1*g; v[j]=.999*v[j]+.001*g*g
            a[j]-=.0025*(m[j]/(1-.9**step))/(np.sqrt(v[j]/(1-.999**step))+1e-8)
        if step%250==0 or step==steps:
            val=evaluate(a,vx,vy);trace.append(dict(step=step,**val))
            print(step,val,flush=True)
            if val["bits"]<best:
                best,best_step,best_a=val["bits"],step,[q.copy() for q in a]
    # Save decimal float32 values, and evaluate the exact reloaded weights.
    checkpoint=dict(version=160,alphabet=ALPHABET,context=K,embedding=E,hidden=H,weights=[np.round(q,6).tolist() for q in best_a],trainDigest=meta["trainDigest"])
    Path("academy-160.json").write_text(json.dumps(checkpoint,separators=(",",":"))+"\n")
    a=load("academy-160.json")
    metrics=dict(version=160,seed=160,steps=steps,selectedStep=best_step,parameters=sum(q.size for q in a),trainDocuments=len(train),validDocuments=len(valid),testDocuments=len(test),trainCharacters=len(ty),initialValidation=initial,validation=evaluate(a,vx,vy),trace=trace,test=evaluate(a,xx,yy),bigram=baseline(tx,ty,xx,yy,2),trigram=baseline(tx,ty,xx,yy,3),trainDigest=meta["trainDigest"],testDigest=meta["testDigest"])
    Path("academy-metrics-160.json").write_text(json.dumps(metrics,indent=2)+"\n")
    print(json.dumps(metrics,indent=2))
def load(path):
    d=json.loads(Path(path).read_text())
    if (d["version"],d["alphabet"],d["context"],d["embedding"],d["hidden"])!=(160,ALPHABET,K,E,H):raise ValueError("incompatible checkpoint")
    a=[np.array(q,dtype='f') for q in d["weights"]]
    if [q.shape for q in a]!=[(N,E),(K*E,H),(H,),(H,N),(N,)] or not all(np.isfinite(q).all() for q in a):raise ValueError("invalid weights")
    return a
def generate(a,prompt,seed=160,n=160,temp=.8):
    rng=np.random.default_rng(seed)
    h=np.pad(encode(prompt),(K,0))[-K:]; out=""
    for _ in range(n):
        p=forward(a,h[None,:])[2][0].astype(float)**(1/temp);p/=p.sum()
        k=rng.choice(N,p=p);out+=ALPHABET[k];h=np.append(h[1:],k)
    return out
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--train");p.add_argument("--steps",type=int,default=3000);p.add_argument("--prompt",default="historien om ");a=p.parse_args()
    if a.train:train(json.loads(Path(a.train).read_text()),a.steps)
    else:print(a.prompt+generate(load("academy-160.json"),a.prompt))

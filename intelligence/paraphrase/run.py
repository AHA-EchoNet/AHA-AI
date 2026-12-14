"""Paired voice and word order test with a matched training intervention."""
import json,sys
from confidence.run import splits,study

NAMES="Oddvar Synnøve Guro Vilhelm Line Sondre Birgit Trond Sunniva Vetle Marit Terje Johanne Jens Agnete Erlend".split()
VERBS=[("tegnet","tegnet"),("fotograferte","fotografert"),("inviterte","invitert"),("kontrollerte","kontrollert")]


def groups():
    for i,a in enumerate(NAMES):
        b,c=NAMES[(i+3)%16],NAMES[(i+7)%16]
        for v,p in VERBS:
            for x,y in ((a,b),(b,a)):
                for src in ("",f" ifølge {c}"):
                    forms=[(f"{x} {v} {y} på fredag",1,0),
                           (f"På fredag {v} {x} {y}",2,0),
                           (f"{y} ble {p} av {x} på fredag",2,1),
                           (f"På fredag ble {y} {p} av {x}",4,1),
                           (f"{y} ble {p} på fredag mens {x} sov",2,2),
                           (f"På fredag ble {y} {p} mens {x} sov",4,2)]
                    yield [(s.split()+src.split(),j,k) for s,j,k in forms]


def varied(train):
    for i,(w,j,k) in enumerate(train):
        # Exchange one of the two source conditions, alternating by name pair.
        if i%2 != (i//64)%2:
            yield w,j,k
            continue
        if k==0:
            yield ["I","går",w[1],w[0],w[2]]+w[3:5]+w[7:],2,k
        elif k==1:
            yield ["I","går","ble",w[0]]+w[2:5]+w[7:],4,k
        else:
            yield w,j,k


def counts(rows):
    rows=list(rows)
    return [sum(r[i]==i//2 for r in rows) for i in range(6)]+[
        sum(tuple(r[:4])==(0,0,1,1) for r in rows),
        sum(r[0]!=r[1] for r in rows),sum(r[2]!=r[3] for r in rows),
        sum(r[i]==1-i//2 for r in rows for i in range(4)),
        sum(r[i]==2 for r in rows for i in range(4))]
def main(seed):
    import torch
    torch.set_num_threads(2)
    model,tok=study.load(seed)
    from aha_tokenizer import BOS,PAD
    model.load_state_dict(torch.load("old/varied.pt",weights_only=True))
    model.eval()

    @torch.no_grad()
    def encode(bank):
        feats=[]
        for i in range(0,len(bank),32):
            batch=bank[i:i+32]
            parts=[[tok.encode(" "+w) for w in r[0]] for r in batch]
            seq=[torch.tensor([BOS]+sum(p,[])) for p in parts]
            h=model.features(torch.nn.utils.rnn.pad_sequence(seq,batch_first=True,padding_value=PAD))
            for v,z,spans,(_,idx,_) in zip(h,seq,parts,batch):
                m=torch.nn.functional.normalize(torch.stack([u.mean(0) for u in v[1:len(z)].split(list(map(len,spans)))]).double())
                feats.append(torch.cat([m.mean(0),m[idx-1:idx+2].flatten()]))
        return torch.stack(feats),torch.tensor([r[2] for r in bank])

    tr,cal,val,test=splits()
    x,y=encode(tr)
    vx,vy=encode(list(varied(tr)))
    assert torch.equal(y,vy)
    probe,_=encode([item for group in groups() for item in group])
    old,labels=encode(test)
    report={}
    for method,f in (("base",x),("mixed",vx)):
        w=torch.linalg.solve(f.T@f+0.1*torch.eye(f.size(1)),f.T@torch.nn.functional.one_hot(y,3).double())
        assert torch.isfinite(w).all()
        rows=(probe@w).argmax(1).reshape(-1,6).tolist()
        correct=(old@w).argmax(1)==labels
        scores=counts(rows)+[int(correct.sum()),int(correct[labels==2].sum())]
        report[method]=dict(scores=scores,rows=rows)
        print("MICRO",seed,method,*scores)
    with open("paraphrase.json","w") as out:
        json.dump(report,out)


if __name__=="__main__":
    main(int(sys.argv[1]))

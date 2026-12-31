"""Compare fixed validation cutoffs and offline equal budgets."""
import sys,json
from confidence.run import splits,study,metrics

NAMES="Ylva Edvin Viljar Eline Sverre Iselin Hilmar Maja Jostein Erle Tiril Amund Iben Trygve Saga Vemund".split()
VERBS="fotograferte beundret malte observerte".split()


def family(front):
    for i,a in enumerate(NAMES):
        b,c=NAMES[(i+5)%16],NAMES[(i+9)%16]
        for v,p in zip(VERBS,"fotografert beundret malt observert".split()):
            for x,y in ((a,b),(b,a)):
                forms=[(f"I går {v} {x} {y} ute",2,0),
                       (f"I går ble {y} {p} av {x}",4,1),
                       (f"I går ble {y} {p} mens {x} sov",4,2),
                       (f"I går ble {y} {p} uten at {x} visste det",4,2)] if front else [
                       (f"{x} {v} {y} under festivalen",1,0),
                       (f"{y} ble {p} av {x} under festivalen",2,1),
                       (f"{y} ble {p} etter at {x} dro",2,2),
                       (f"{y} ble {p} ved siden av {x}",2,2)]
                for sentence,j,k in forms:
                    for src in ("",f" ifølge {c}"):
                        yield (sentence+src).split(),j,k


def choose(rows):
    # Each row contains cutoff and two validation count vectors.
    return max((r for r in rows if all(m[0]*5>=2*n for m,n in r[1])),
               key=lambda r:(sum(m[-1] for m,n in r[1]),-sum(m[2] for m,n in r[1]),r[0]))


def quota(scores,guess):
    import torch
    order=scores.argsort(descending=True,stable=True)
    out=torch.full_like(guess,2)
    keep=order[:len(order)//2]
    out[keep]=guess[keep]
    return out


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
    w=torch.linalg.solve(x.T@x+0.1*torch.eye(x.size(1)),x.T@torch.nn.functional.one_hot(y,3).double())
    def score(bank):
        f,y=encode(bank)
        logits=f@w
        assert torch.isfinite(logits).all()
        return logits,y
    a,b=score(cal)
    temp=min([0.05,0.1,0.2,0.5,1.,2.,5.,10.],key=lambda t:torch.nn.functional.cross_entropy(a/t,b).item())
    def prepare(bank):
        z,y=score(bank)
        best,g=z[:,:2].max(1)
        margin=best-torch.maximum(z[:,2],z[:,:2].min(1).values)
        return y,g,dict(raw=z.softmax(1)[:,:2].max(1).values,
                        temp=(z/temp).softmax(1)[:,:2].max(1).values,
                        margin=margin.sigmoid())
    validation=[prepare(bank) for bank in (val,test)]
    report=dict(seed=seed,temperature=temp)
    cuts={}
    for method in ("raw","temp","margin"):
        def evaluate(t):
            return [(metrics(y,torch.where(s[method]>=t,g,2)),len(y)) for y,g,s in validation]
        cuts[method],report[method]=choose([(i/100,evaluate(i/100)) for i in range(101)])
    report["cuts"]=cuts
    for front in (False,True):
        y,g,s=prepare(list(family(front)))
        for method,t in cuts.items():
            prob=s[method]
            for policy,pred in (("half",quota(prob,g)),("fixed",torch.where(prob>=t,g,2))):
                key=f"{int(front)}-{method}-{policy}"
                report[key]=metrics(y,pred)
                print("MICRO",seed,key,*report[key])
            if method!="margin":
                err=prob-(g==y).double()
                bins=(prob*10).long().clamp_max(9)
                key=f"{int(front)}-{method}-cal"
                report[key]=[float(err.square().mean()),float(sum(err[bins==i].sum().abs() for i in range(10))/len(y))]
                print("MICRO",seed,key,*report[key])
    with open("answer_rate.json","w") as f:
        json.dump(report,f)


if __name__=="__main__":
    main(int(sys.argv[1]))

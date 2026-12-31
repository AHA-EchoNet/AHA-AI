"""Matched temporal adjunct control on frozen Micro."""
import json,sys
from paraphrase.run import splits,study,varied,counts,groups

TIMES=("i morges","sist mandag","for to dager siden")
NAMES="Oskar Bente Geir Alva Hilda Stian Ine Henrik Nora Magne Berit Ronja Isak Andreas Lise Emil".split()
VERBS=[("filmet","filmet"),("observerte","observert"),("intervjuet","intervjuet"),("portretterte","portrettert")]


def timed(train,balance):
    for i,(w,j,k) in enumerate(varied(train)):
        if k!=2:
            yield w,j,k
            continue
        front=balance and i%2==(i//64)%2
        if j==2:
            if front:
                yield ["I","går","ble",w[0]]+w[2:],4,k
            else:
                yield w[:3]+["i","går"]+w[3:],2,k
        elif front:
            yield ["I","dag",w[1],w[0]]+w[2:],2,k
        else:
            yield w[:2]+["i","dag"]+w[2:],1,k


def probes(time):
    pre=time.capitalize()
    n=len(time.split())
    for i,a in enumerate(NAMES):
        b,c=NAMES[(i+5)%16],NAMES[(i+9)%16]
        for v,p in VERBS:
            for x,y in ((a,b),(b,a)):
                for src in ("",f" ifølge {c}"):
                    tail=f"før {x} kom" if i%2 else f"mens {x} var bortreist"
                    forms=[(f"{x} {v} {y} {time}",1,0),
                           (f"{pre} {v} {x} {y}",n,0),
                           (f"{y} ble {p} av {x} {time}",2,1),
                           (f"{pre} ble {y} {p} av {x}",n+2,1),
                           (f"{y} ble {p} {time} {tail}",2,2),
                           (f"{pre} ble {y} {p} {tail}",n+2,2)]
                    yield [((s+src).split(),j,k) for s,j,k in forms]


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
    old,labels=encode(test)
    banks=[groups()]+[probes(t) for t in TIMES]
    features=[encode([row for group in bank for row in group])[0] for bank in banks]
    report={}
    for method,bank in (("base",tr),("mixed",varied(tr)),("late",timed(tr,False)),("balanced",timed(tr,True))):
        f,y=encode(list(bank))
        w=torch.linalg.solve(f.T@f+0.1*torch.eye(f.size(1)),f.T@torch.nn.functional.one_hot(y,3).double())
        assert torch.isfinite(w).all()
        correct=(old@w).argmax(1)==labels
        print("MICRO",seed,method+"-old",int(correct.sum()),int(correct[labels==2].sum()))
        report[method]=dict(old=correct.tolist(),banks=[])
        for i,probe in enumerate(features):
            rows=(probe@w).argmax(1).reshape(-1,6).tolist()
            scores=counts(rows)
            report[method]["banks"].append(dict(scores=scores,rows=rows))
            print("MICRO",seed,method+str(i),*scores)
    with open("time_order.json","w") as out:
        json.dump(report,out)


if __name__=="__main__":
    main(int(sys.argv[1]))

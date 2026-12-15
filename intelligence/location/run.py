"""Rotate held-out location phrases, keeping all candidate names."""
import json,sys
from names.run import TRAIN
from two_stage.run import NAMES,VERBS,study

PLACES=("hos","bak","ved siden av","i nærheten av")
LEARN=[("tegnet","tegnet"),("filmet","filmet"),("fotograferte","fotografert"),("intervjuet","intervjuet")]
TEST=[("malte","malt"),("observerte","observert"),("portretterte","portrettert"),("skisserte","skissert")]
UNKNOWN=3
GOLD=(0,1,2,3,3,3)


def groups(place,train):
    pool=TRAIN if train else NAMES
    for i,a in enumerate(pool):
        b,c=pool[(i+3)%len(pool)],pool[(i+7)%len(pool)]
        for x,y in ((a,b),(b,a)):
            for v,p in LEARN if train else TEST:
                loc=f"{place} {c}"
                passive=f"{y} ble {p}"
                front=f"{loc[0].upper()+loc[1:]} ble {y} {p}"
                n=len(loc.split())
                link="før" if train or x==a else "etter"
                forms=[(f"{x} {v} {y} {loc}",1),
                       (f"{passive} av {x} {loc}",2),
                       (f"{front} av {x}",n+2),
                       (f"{passive} {loc}",2),
                       (f"{passive} {link} {x} {loc}",2),
                       (f"{front} {link} {x}",n+2)]
                yield [(s.split(),j,k) for (s,j),k in zip(forms,GOLD)]


def positions(words):
    result=[i for i,w in enumerate(words) if w in TRAIN or w in NAMES]
    if len(result) not in (2,3):
        raise ValueError(words)
    return result


def stats(rows):
    answers=correct=false=wrong=back=front=single=active=loc=0
    for r in rows:
        active+=r[0]==0
        back+=r[1]==1 and r[4]==3
        front+=r[2]==2 and r[5]==3
        single+=r[3]!=3
        for g,k,l in zip(r,GOLD,(2,2,0,1,2,0)):
            answers+=g!=3
            correct+=g==k and k!=3
            false+=g!=3 and k==3
            wrong+=g!=3 and k!=3 and g!=k
            loc+=g==l
    return [answers,correct,false,wrong,back,front,single,active,loc]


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
            for v,z,spans,(words,idx,_) in zip(h,seq,parts,batch):
                m=torch.nn.functional.normalize(torch.stack([u.mean(0) for u in v[1:len(z)].split(list(map(len,spans)))]).double())
                ids=positions(words)
                people=[m[j] for j in ids]
                if len(ids)==2:
                    people.append(torch.zeros_like(m[0]))
                feats.append(torch.cat([m.mean(0),m[idx-1:idx+2].flatten(),*people]))
        return torch.stack(feats),torch.tensor([r[2] for r in bank]),torch.tensor([len(positions(r[0])) for r in bank])

    def data(p,train):
        return encode([r for group in groups(p,train) for r in group])
    train=[data(p,True) for p in PLACES]
    test=[data(p,False) for p in PLACES]
    report={}
    for omit in range(4):
        x,y,_=[torch.cat(parts) for parts in zip(*(t for i,t in enumerate(train) if i!=omit))]
        for mode in ("window","names"):
            def features(z):
                return z if mode=="names" else z[:,:z.size(1)//7*4].contiguous()
            f=features(x)
            w=torch.linalg.solve(f.T@f+0.1*torch.eye(f.size(1)),f.T@torch.nn.functional.one_hot(y,4).double())
            assert torch.isfinite(w).all()
            for i,(z,_,size) in enumerate(test):
                pred=features(z)@w
                pred[size==2,2]=-torch.inf
                rows=pred.argmax(1).reshape(-1,6).tolist()
                key=f"{mode}-{omit}-{i}"
                report[key]=rows
                print("MICRO",seed,key,*stats(rows),*[sum(stats([r for j,r in enumerate(rows) if (j//4)%2==side])[4:6]) for side in (0,1)])
    with open("location.json","w") as out:
        json.dump(report,out)


if __name__=="__main__":
    main(int(sys.argv[1]))

"""Separate evidence for an actor from identification of that actor."""
import sys,json
from candidates.run import positions,select,study,splits,fresh,counts
from answer_rate.run import quota

TIMES=("forrige uke","i april","for fem dager siden")
NAMES="Ingrid Emilie Sverre Bjarne Frøya Elsebeth Nicolai Malene Hedda Albert Kajsa Vidar Gunhild Joakim Silje Steinar".split()
VERBS=[("filmet","filmet"),("fotograferte","fotografert"),("intervjuet","intervjuet"),("tegnet","tegnet")]


def bank(t):
    n=len(t.split())
    for i,a in enumerate(NAMES):
        b,c=NAMES[(i+3)%16],NAMES[(i+7)%16]
        for x,y in ((a,b),(b,a)):
            for v,p in VERBS:
                for src in ("",f" ifølge {c}"):
                    for front in (False,True):
                        pre,post=(t.capitalize()+" ","") if front else (""," "+t)
                        active=f"{v} {x} {y}" if front else f"{x} {v} {y}"
                        yield (pre+active+post+src).split(),n if front else 1,0
                        for link,k in (("av",1),("hos",2),("i nærheten av",2)):
                            passive=f"ble {y} {p}" if front else f"{y} ble {p}"
                            yield (pre+passive+" "+link+" "+x+post+src).split(),n+2 if front else 2,k


def metrics(rows):
    answered=right=false=wrong=pairs=near=0
    for a,b,c,d in rows:
        pairs+=b==1 and c==2
        near+=d!=2
        for g,y in zip((a,b,c,d),(0,1,2,2)):
            answered+=g!=2
            right+=g==y and y!=2
            false+=g!=2 and y==2
            wrong+=g!=2 and y!=2 and g!=y
    return [answered,right,false,wrong,pairs,near]


def fit(x,y):
    import torch
    def ridge(f,label,k):
        target=torch.nn.functional.one_hot(label,k).double()
        w=torch.linalg.solve(f.T@f+0.1*torch.eye(f.size(1)),f.T@target)
        assert torch.isfinite(w).all()
        return w
    known=y!=2
    return ridge(x,y,3),ridge(x,known.long(),2),ridge(x[known],y[known],2)


def scores(z,weights):
    joint,gate,person=[z@w for w in weights]
    best,name=joint[:,:2].max(1)
    evidence=gate[:,1]-gate[:,0]
    return {"joint":(best-joint[:,2],name),"gate":(evidence,name),
            "split":(evidence,person.argmax(1))}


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
                feats.append(torch.cat([m.mean(0),m[idx-1:idx+2].flatten(),m[positions(words)].flatten()]))
        return torch.stack(feats),torch.tensor([r[2] for r in bank])

    tr,cal,val,test=splits()
    train,y=encode(tr)
    old,labels=encode(test)
    prior,_=encode([r for g in fresh("forrige uke") for r in g])
    probes=[encode(list(bank(t)))[0] for t in TIMES]
    report={}
    for mode in ("window","names"):
        weights=fit(select(train,mode).contiguous(),y)
        def evaluate(features):
            return scores(select(features,mode),weights)
        def fixed(s,g):
            return torch.where(s>=0,g,2)
        for method,(s,g) in evaluate(old).items():
            key=mode+"-"+method
            ok=fixed(s,g)==labels
            previous=counts(fixed(*evaluate(prior)[method]).reshape(-1,6).tolist())
            print("MICRO",seed,key+"-prior",int(ok.sum()),int(ok[labels==2].sum()),previous[6])
            report[key]=[]
        for i,z in enumerate(probes):
            for method,(s,g) in evaluate(z).items():
                key=mode+"-"+method
                report[key].append([s.tolist(),g.tolist()])
                for policy,pred in (("fixed",fixed(s,g)),("half",quota(s,g))):
                    result=metrics(pred.reshape(-1,4).tolist())
                    print("MICRO",seed,key+"-"+policy+str(i),*result)
    with open("two_stage.json","w") as out:
        json.dump(report,out)


if __name__=="__main__":
    main(int(sys.argv[1]))

"""Temperature and abstention fitted before final scoring."""
import json,sys
from uncertainty.run import cases,study,TEST


def final():
    names="Astrid Inge Tora Knutine Einar Elin Håkon Mikkel Solveig Livian Arvid Selma Toril Espen Annikki Torunn".split()
    for i,a in enumerate(names):
        b,c=names[(i+3)%16],names[(i+7)%16]
        for past,part in (("filmet","filmet"),("reddet","reddet"),("intervjuet","intervjuet"),("vekket","vekket")):
            for x,y in ((a,b),(b,a)):
                forms=[(f"{x} {past} {y} på kontoret mandag morgen",0),
                       (f"{y} ble {part} av {x} mandag morgen",1),
                       (f"{y} ble {part} ved huset til {x}",2),
                       (f"{y} ble {part} før {x} kom hjem",2)]
                for text,k in forms:
                    for src in ("",f" ifølge {c}"):
                        yield (text+src).split(),1 if k==0 else 2,k


def splits():
    tr=[r[:3] for r in cases(True)]
    prior=list(cases(False))
    return [tr]+[[r[:3] for r in prior if r[3] in pool or (r[2]==2 and r[4] in pool)]
                 for pool in (TEST[:16],TEST[16:])]+[list(final())]


def metrics(y,pred):
    answered=pred!=2
    return [int(t.sum()) for t in (answered,answered&(pred==y),answered&(y==2),
                                    (~answered)&(y!=2),pred==y)]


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
    def decide(logits,cut):
        prob=(logits/temp).softmax(1)
        conf,guess=prob[:,:2].max(1)
        return torch.where(conf>=cut,guess,2)
    v,vy=score(val)
    def utility(cut):
        m=metrics(vy,decide(v,cut))
        return m[-1],-m[2],cut
    threshold=max([i/100 for i in range(101)],key=utility)
    z,ty=score(test)
    report=dict(seed=seed,temperature=temp,threshold=threshold,validation=utility(threshold))
    print("MICRO",seed,"params",temp,threshold)
    for key,pred in (("raw",z.argmax(1)),("selected",decide(z,threshold)),("always",torch.full_like(ty,2))):
        report[key]=metrics(ty,pred)
        print("MICRO",seed,key,*report[key])
    for key,t in (("before",1.),("after",temp)):
        conf,choice=(z/t).softmax(1)[:,:2].max(1)
        correct=choice==ty
        bins=[]
        for j in range(10):
            mask=(conf*10).long().clamp_max(9)==j
            bins.append([int(mask.sum()),float(conf[mask].sum()),int(correct[mask].sum())])
        brier=float(((conf-correct.double())**2).mean())
        ece=sum(abs(p-r) for _,p,r in bins)/len(ty)
        report[key]=dict(bins=bins,brier=brier,ece=ece)
        print("MICRO",seed,key,brier,ece)
    report["items"]=[(int(y),int(g),float(p)) for y,g,p in zip(ty,choice,conf)]
    with open("confidence.json","w") as f:
        json.dump(report,f)


if __name__=="__main__":
    main(int(sys.argv[1]))

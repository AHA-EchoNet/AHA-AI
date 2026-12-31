"""Compare local and global readouts with a supplied target verb."""
import json,sys
from balanced.run import TRAIN,TEST,TRAIN_VERBS,HELD,study

UNKNOWN="ukjent"


def cases(train):
    names=TRAIN if train else TEST
    for i,a in enumerate(names):
        b,c=(names[(i+7)%len(names)],names[(i+13)%len(names)])
        for past,inf,part,s in TRAIN_VERBS if train else HELD:
            for x,y in ((a,b),(b,a)):
                forms=[
                    (f"{x} {past} {y} på skolen i går",past,0),
                    (f"{y} ble {part} av {x} i går",part,1),
                    (f"{y} ble {part} i nærheten av {x}",part,2),
                    (f"{y} {s} på skolen like nær {x}",s,2)
                ] if train else [
                    (f"{x} {past} {y} av egen fri vilje",past,0),
                    (f"{y} {s} av {x} hver eneste dag",s,1),
                    (f"{y} {s} av og til nær {x}",s,2),
                    (f"{y} ble {part} mens {x} ventet ute",part,2)]
                for text,v,k in forms:
                    for source in (False,True):
                        words=(text+(f" ifølge {c}" if source else "")).split()
                        yield words,words.index(v),k,(x if k!=2 else UNKNOWN),y,source


def decode(names,label):
    a,b=names[:2]
    return ((a,b),(b,a),(UNKNOWN,a))[label]


def main(seed):
    import torch
    torch.set_num_threads(2)
    model,tok=study.load(seed)
    from aha_tokenizer import BOS,PAD
    model.load_state_dict(torch.load("old/varied.pt",weights_only=True))
    torch.manual_seed(seed)
    control=type(model)(**model.config)
    tr,te=list(cases(True)),list(cases(False))
    data=tr+te
    n=len(tr)
    gold=torch.tensor([r[2] for r in tr])
    report={}

    @torch.no_grad()
    def run(net,tag):
        net.eval()
        modes={m:[] for m in ("whole","local","bag","ordered")}
        for start in range(0,len(data),32):
            batch=data[start:start+32]
            parts=[[tok.encode(" "+w) for w in r[0]] for r in batch]
            seq=[torch.tensor([BOS]+sum(p,[])) for p in parts]
            h=net.features(torch.nn.utils.rnn.pad_sequence(seq,batch_first=True,padding_value=PAD))
            for v,z,spans,(_,idx,*_) in zip(h,seq,parts,batch):
                ctx=torch.stack([u.mean(0) for u in v[1:len(z)].split(list(map(len,spans)))])
                raw=torch.stack([net.token(torch.tensor(p)).mean(0) for p in spans])
                for name,matrix in (("whole",ctx),("local",ctx),("bag",raw),("ordered",raw)):
                    m=torch.nn.functional.normalize(matrix.double())
                    feat=m.mean(0) if name in ("whole","bag") else m[idx-1:idx+2].flatten()
                    modes[name].append(feat)
        for mode in ("whole","local","combined"):
            f=torch.cat([torch.stack(modes[m]) for m in (("whole","local") if mode=="combined" else (mode,))],1)
            def fit(x,y):
                return f[n:]@torch.linalg.solve(x.T@x+0.1*torch.eye(x.size(1)),x.T@y.double())
            direct=fit(f[:n],torch.nn.functional.one_hot(gold,3)).argmax(1)
            known=gold!=2
            gate=fit(f[:n],2*known.long()-1)
            role=fit(f[:n][known],2*gold[known]-1)
            assert torch.isfinite(gate).all() and torch.isfinite(role).all()
            staged=torch.where(gate>0,(role>0).long(),2)
            for method,guesses in (("direct",direct),("staged",staged)):
                cm=torch.zeros(2,3,3,dtype=torch.long)
                for row,g in zip(te,guesses.tolist()):
                    cm[int(row[-1]),row[2],g]+=1
                key=f"{tag}-{mode}-{method}"
                report[key]=cm.tolist()
                total=cm.sum(0)
                print("MICRO",seed,key,*total.flatten().tolist(),*cm[:,2,:2].sum(1).tolist())
    run(model,"micro")
    run(control,"random")
    with open("uncertainty.json","w") as f:
        json.dump(report,f)


if __name__=="__main__":
    main(int(sys.argv[1]))

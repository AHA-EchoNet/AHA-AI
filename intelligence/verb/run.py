"""Compare local and global readouts with a supplied target verb."""
import json,sys
from balanced.run import TRAIN,TEST,TRAIN_VERBS,HELD,study

UNKNOWN="ukjent"


def cases(train):
    names=TRAIN if train else TEST
    for i,a in enumerate(names):
        b=names[(i+7)%len(names)]
        for past,inf,part,s in TRAIN_VERBS if train else HELD:
            for x,y in ((a,b),(b,a)):
                if train:
                    forms=[
                        (f"{x} {past} {y} på skolen i går",past),
                        (f"{y} ble {part} av {x} i går",part),
                        (f"{y} ble {part} på skolen ifølge {x}",part),
                        (f"{x} ble glad og {past} {y} straks",past),
                        (f"{y} {s} av {x} på skolen nå",s),
                        (f"{y} {s} på skolen nå ifølge {x}",s)]
                else:
                    forms=[
                        (f"{x} {past} {y} på kontoret mandag morgen",past),
                        (f"{y} ble {part} av {x} mandag morgen",part),
                        (f"{y} ble {part} mandag morgen ifølge {x}",part),
                        (f"{x} ble glad av å {inf} {y}",inf),
                        (f"{y} blir ofte {part} av {x} her",part),
                        (f"{y} blir ofte {part} her ifølge {x}",part),
                        (f"{x} {past} {y} av og til ute",past),
                        (f"{y} {s} ofte av {x} etter skolen",s),
                        (f"{y} {s} av og til nær {x}",s)]
                for j,(text,v) in enumerate(forms):
                    words=text.split()
                    yield words,words.index(v),j%3,(x if j%3!=2 else UNKNOWN),y,j//3


def decode(names,label):
    a,b=names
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
        for mode,features in modes.items():
            f=torch.stack(features)
            x=f[:n]
            w=torch.linalg.solve(x.T@x+0.1*torch.eye(x.size(1)),x.T@torch.nn.functional.one_hot(gold,3).double())
            scores=f[n:]@w
            assert torch.isfinite(scores).all()
            cm=torch.zeros(3,3,dtype=torch.long)
            by=[0]*9
            for (words,idx,label,actor,target,pattern),guess in zip(te,scores.argmax(1).tolist()):
                cm[label,guess]+=1
                names=[t for t in words if t in TEST]
                by[3*pattern+label]+=int(decode(names,guess)==(actor,target))
            key=tag+"-"+mode
            report[key]=dict(matrix=cm.tolist(),patterns=by)
            print("MICRO",seed,key,*cm.flatten().tolist(),*by)
    run(model,"micro")
    run(control,"random")
    with open("verb.json","w") as f:
        json.dump(report,f)


if __name__=="__main__":
    main(int(sys.argv[1]))

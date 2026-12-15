"""Compare two explicit candidate vectors with equal-width boundary controls."""
import json,sys
from time_order.run import splits,study,counts,timed,varied,probes,TIMES

NEW=("i natt","forrige uke","for tre uker siden")
PEOPLE="Linn Halvor Frida Magnus Oda Gustav Amalie Sindre Mari Johan Sofie Arne Tuva Ludvig Vilde Martin".split()
ACTIONS=[("oppsøkte","oppsøkt"),("kontaktet","kontaktet"),("overrasket","overrasket"),("gjenkjente","gjenkjent")]


def fresh(time):
    n=len(time.split())
    for i,a in enumerate(PEOPLE):
        b,c=PEOPLE[(i+5)%16],PEOPLE[(i+9)%16]
        for v,p in ACTIONS:
            for x,y in ((a,b),(b,a)):
                for src in ("",f" ifølge {c}"):
                    tail=f"etter at {x} dro" if i%2 else f"mens {x} sov"
                    forms=[(f"{x} {v} {y} {time}",1,0),
                           (f"{time.capitalize()} {v} {x} {y}",n,0),
                           (f"{y} ble {p} av {x} {time}",2,1),
                           (f"{time.capitalize()} ble {y} {p} av {x}",n+2,1),
                           (f"{y} ble {p} {time} {tail}",2,2),
                           (f"{time.capitalize()} ble {y} {p} {tail}",n+2,2)]
                    yield [((s+src).split(),j,k) for s,j,k in forms]


def positions(words):
    # Only for generated banks. Never consult the role label.
    end=words.index("ifølge") if "ifølge" in words else len(words)
    names=[i for i,w in enumerate(words[:end]) if w[0].isupper()
           and not (i==0 and w in {"I","Sist","For","Forrige"})]
    if len(names)!=2:
        raise ValueError(words)
    return [0,end-1]+names


def select(f,mode):
    d=f.size(1)//8
    if mode=="window":
        return f[:,:4*d]
    if mode=="edges":
        return f[:,:6*d]
    if mode=="names":
        import torch
        return torch.cat([f[:,:4*d],f[:,6*d:]],1)
    raise ValueError(mode)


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
    old,labels=encode(test)
    banks=[probes(t) for t in TIMES]+[fresh(t) for t in NEW]
    features=[encode([row for group in bank for row in group])[0] for bank in banks]
    report={}
    for method,bank in (("base",tr),("mixed",varied(tr)),("balanced",timed(tr,True))):
        full,y=encode(list(bank))
        for mode in ("window","edges","names"):
            key=method+"-"+mode
            f=select(full,mode).contiguous()
            w=torch.linalg.solve(f.T@f+0.1*torch.eye(f.size(1)),f.T@torch.nn.functional.one_hot(y,3).double())
            assert torch.isfinite(w).all()
            correct=(select(old,mode)@w).argmax(1)==labels
            rows=[(select(z,mode)@w).argmax(1).reshape(-1,6).tolist() for z in features]
            report[key]=dict(old=correct.tolist(),rows=rows)
            for tag,subset in (("repeat",rows[:3]),("new",rows[3:])):
                scores=counts([r for block in subset for r in block])
                print("MICRO",seed,key+"-"+tag,*scores,int(correct.sum()),int(correct[labels==2].sum()),
                      *[counts(block)[6] for block in subset])
    with open("candidates.json","w") as out:
        json.dump(report,out)


if __name__=="__main__":
    main(int(sys.argv[1]))

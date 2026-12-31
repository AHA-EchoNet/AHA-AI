"""Equal sample budgets; frozen encoder and independent held templates."""
import sys,json
from bridge.run import rows,TRAIN,TEST,study

TRAIN_VERBS=[("hjalp","hjelpe","hjulpet","hjelpes"),("fulgte","følge","fulgt","følges"),
             ("stoppet","stoppe","stoppet","stoppes"),("besøkte","besøke","besøkt","besøkes")]
HELD=[("støttet","støtte","støttet","støttes"),("hentet","hente","hentet","hentes"),
      ("varslet","varsle","varslet","varsles"),("trøstet","trøste","trøstet","trøstes")]


def training(variant):
    if variant=="old":
        for w,_,_,label in rows(True):
            yield w,label
        return
    for i,a in enumerate(TRAIN):
        b=TRAIN[(i+7)%len(TRAIN)]
        for j,(v,inf,p,s) in enumerate(TRAIN_VERBS):
            for x,y in ((a,b),(b,a)):
                k=(i+j)%4 if variant=="varied" else 0
                active=[f"{x} {v} {y} på skolen i går",
                        f"{x} ble overrasket og {v} {y} straks",
                        f"{x} {v} {y} av ren god vilje",
                        f"{x} ble sliten av å {inf} {y}"]
                passive=[f"{y} ble {p} av {x} i går",
                         f"{y} blir {p} av {x} på skolen",
                         f"{y} {s} av {x} på skolen nå",
                         f"{y} er blitt {p} av {x} før"]
                yield active[k].split(),False
                yield passive[k].split(),True


def exam():
    for i,a in enumerate(TEST):
        b,c=TEST[(i+7)%len(TEST)],TEST[(i+13)%len(TEST)]
        for v,inf,p,s in HELD:
            for x,y in ((a,b),(b,a)):
                patterns=[f"{x} {v} {y} tidlig på morgenen",
                          f"{x} ble hjemme og {v} {y}",
                          f"{x} {v} {y} av ren omtanke",
                          f"{x} ble glad av å {inf} {y} igjen",
                          f"{y} ble {p} av {x} tidlig",
                          f"{y} blir {p} av {x} hjemme",
                          f"{y} {s} av {x} hver morgen",
                          f"{y} har blitt {p} av {x} flere ganger"]
                for k,t in enumerate(patterns):
                    for src in (False,True):
                        yield (t+(" ifølge "+c if src else "")).split(),k,src


def gate(active,passive):
    return min(active,passive)>=0.75


def main(seed):
    import torch
    torch.set_num_threads(2)
    model,tok=study.load(seed)
    from aha_tokenizer import BOS,PAD
    model.load_state_dict(torch.load("old/varied.pt",weights_only=True))
    torch.manual_seed(seed)
    control=type(model)(**model.config)
    banks={k:list(training(k)) for k in ("old","equal","varied")}
    test=list(exam())
    report={}

    @torch.no_grad()
    def features(net,texts):
        net.eval()
        result=[]
        for i in range(0,len(texts),32):
            parts=[[tok.encode(" "+w) for w in words] for words in texts[i:i+32]]
            seq=[torch.tensor([BOS]+sum(p,[])) for p in parts]
            h=net.features(torch.nn.utils.rnn.pad_sequence(seq,batch_first=True,padding_value=PAD))
            for v,s,spans in zip(h,seq,parts):
                states=torch.stack([u.mean(0) for u in v[1:len(s)].split(list(map(len,spans)))])
                result.append(torch.nn.functional.normalize(states.double()).mean(0))
        return torch.stack(result)

    for tag,net in (("micro",model),("random",control)):
        z=features(net,[w for w,_,_ in test])
        for key,bank in banks.items():
            x=features(net,[w for w,_ in bank])
            y=torch.tensor([1. if label else -1. for _,label in bank],dtype=torch.double)
            w=torch.linalg.solve(x.T@x+0.1*torch.eye(x.size(1)),x.T@y)
            pred=z@w
            assert torch.isfinite(pred).all()
            hits=[[0]*8 for _ in range(2)]
            for score,(_,k,src) in zip(pred,test):
                hits[int(src)][k]+=int(bool(score>0)==(k>=4))
            counts=[sum(h[start:start+4]) for h in hits for start in (0,4)]
            ok=gate((counts[0]+counts[2])/2048,(counts[1]+counts[3])/2048)
            print("MICRO",seed,tag+"-"+key,*counts,int(ok),*map(sum,zip(*hits)))
            report[tag+"-"+key]=hits
    with open("balanced.json","w") as f:
        json.dump(report,f)


if __name__=="__main__":
    main(int(sys.argv[1]))

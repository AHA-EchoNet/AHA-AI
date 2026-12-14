"""Paired validation, early stopping and independent final evaluation."""
from micro51.run import batches,reading,check,banks,study
import sys,json
from pathlib import Path


def probes(final):
    names=("Dagny Selmer Aksel Helle Truls Mathea Lotte Iver" if final else
           "Tobiasine Hilmar Edvin Eline Tiril Oddvar Berit Magne").split()
    verbs=("hoppet klappet plystret vinket" if final else "lo hostet nikket danset").split()
    data=[[] for _ in range(4)]
    for i,a in enumerate(names):
        b=names[(i+3)%8]
        for j,v in enumerate(verbs):
            day=("mandag","tirsdag","onsdag","torsdag")[j]
            q=f"Stemmer det at {a} {v}?" if final else f"Er det sant at {a} {v}?"
            for k in (0,1):
                neg=" ikke" if k else ""
                group="Ingen" if k else "Alle"
                x,y=(b,a) if k else (a,b)
                n=f"På scenen {v} {a}{neg}." if final else f"{a} {v}{neg} ute."
                g=f"{a} var i parken. {group} i parken {v}." if final else f"{a} var på tur. {group} på turen {v}."
                order=f"På {day} kom {y} etter {x}." if final else f"På {day} kom {x} før {y}."
                actor=f"På {day} ble {y} filmet av {x}." if final else f"På {day} filmet {x} {y}."
                for pool,s in zip(data,[n+" "+q,g+" "+q,order+f" Kom {a} først?",actor+f" Filmet {a} den andre?"]):
                    pool.append((s,k))
    return data


def audit(seed):
    check()
    used={s for b in list(batches(seed,"mix"))+banks()+[list(reading())] for s,y in b}
    for final in (False,True):
        for bank in probes(final):
            texts={s for s,y in bank}
            assert len(texts)==64 and not texts&used
            assert [y for s,y in bank]==[0,1]*32
            used.update(texts)


def main(seed):
    import torch
    audit(seed)
    torch.set_num_threads(2)
    model,tok=study.load(seed)
    path=Path("previous/old/varied.pt")
    meta=json.loads(Path("previous/micro5.json").read_text())
    assert study.checksum(path)==meta["source"]
    state=torch.load(path,weights_only=True)
    cache={}
    def enc(s):
        if s not in cache:
            cache[s]=study.encode(tok,s)
        return cache[s]

    @torch.no_grad()
    def assess(data):
        model.eval()
        hits=[]
        for bank in data:
            rows=[enc(s) for s,y in bank]
            out=torch.cat([study.scores(model,rows[i:i+16]) for i in range(0,len(rows),16)])
            assert torch.isfinite(out).all()
            hits.append([int(r[y]>r[1-y]) for r,(_,y) in zip(out,bank)])
        return hits

    model.load_state_dict(state)
    val=probes(False)
    baseline=list(map(sum,assess(val)))
    report={"validation":baseline}
    arms=["base"]
    for locked in (False,True):
        for rate in (1e-4,3e-5):
            tag=("lock" if locked else "full")+("low" if rate<1e-4 else "high")
            arms.append(tag)
            model.load_state_dict(state)
            model.requires_grad_(True)
            if locked:
                model.token.requires_grad_(False)
                for layer in list(model.stack.layers)[:max(1,len(model.stack.layers)//2)]:
                    layer.requires_grad_(False)
            torch.manual_seed(seed)
            opt=torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],lr=rate)
            best,chosen,trace,stale=sum(baseline),0,[],0
            target=Path(tag+".pt")
            torch.save(state,target)
            for step,batch in enumerate(batches(seed,"mix"),1):
                model.train()
                opt.zero_grad()
                loss=torch.nn.functional.cross_entropy(study.scores(model,[enc(t) for t,y in batch]),torch.tensor([y for t,y in batch]))
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
                opt.step()
                if step%24:
                    continue
                v=list(map(sum,assess(val)))
                trace.append(v)
                if any(a<b-3 for a,b in zip(v,baseline)):
                    break
                if sum(v)>best:
                    best,chosen,stale=sum(v),step,0
                    torch.save(model.state_dict(),target)
                else:
                    stale+=1
                    if stale==3:
                        break
            assert all(torch.equal(p,state[n]) for n,p in model.named_parameters() if not p.requires_grad)
            report[tag]=dict(trace=trace,chosen=chosen,end=step,sha=study.checksum(target))
    final=banks()+[list(reading())]+probes(True)
    for tag in arms:
        model.load_state_dict(state if tag=="base" else torch.load(tag+".pt",weights_only=True))
        hits=assess(final)
        if tag=="base":
            assert hits[:9]==meta["base"]["hits"]
            report[tag]=dict(chosen=0,end=0)
        report[tag]["hits"]=hits
        paired=lambda h:sum(a*b for a,b in zip(h[::2],h[1::2]))
        print("MICRO",seed,tag,report[tag]["chosen"],report[tag]["end"],*map(sum,hits),sum(map(paired,hits[4:8])),sum(map(paired,hits[-4:])))
    Path("report.json").write_text(json.dumps(report))


if __name__=="__main__":
    main(int(sys.argv[1]))

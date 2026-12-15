"""Rollback after a repeated measured loss. Keep the uninterrupted control."""
import sys,json
from pathlib import Path
from micro53.run import validate,study,monitors,contrast,batches,banks,reading


def final():
    names="Audun Vibeke Linnea Hallvard Dag Gerd Torunn Jostein".split()
    for i,a in enumerate(names):
        b=names[(i+3)%8]
        for v,n in zip(("spilte","øvde","deltok","sang"),("spille","øve","delta","synge")):
            for k in (0,1):
                neg=" ikke" if k else ""
                x,y=(b,a) if k else (a,b)
                yield [(f"{a} kom tidlig. {a} {v}{neg} den dagen. {v.capitalize()} {a}?",k),
                       (f"{a} var på plass. {'Ingen' if k else 'Alle'} som var der {v}. {v.capitalize()} {a}?",k),
                       (f"{x} begynte å {n}. Litt senere begynte {y}. Begynte {a} først?",k),
                       (f"{y} {v} mens {x} tok bilder av {y}. Var {a} fotografen?",k)]


def audit(seed):
    validate(seed)
    used={s for b in list(batches(seed,"mix"))+banks()+[list(reading()),list(contrast())]+monitors() for s,y in b}
    for bank in zip(*final()):
        texts={s for s,y in bank}
        assert len(texts)==64 and not texts&used
        assert [y for s,y in bank]==[0,1]*32
        used.update(texts)


def decision(start,current,prior):
    bad={i for i,(x,y) in enumerate(zip(start,current)) if x-y>6}
    return bad,bool(prior&bad)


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
    m=monitors()
    val=[m[0]+m[1],m[2]+m[3],list(contrast())]
    start=list(map(sum,assess(val)))
    report={"start":start}
    samples=list(batches(seed,"mix"))
    for tag,rate in (("high",1e-4),("low",3e-5)):
        torch.manual_seed(seed)
        model.load_state_dict(state)
        opt=torch.optim.AdamW(model.parameters(),lr=rate)
        safe=Path(tag+".pt")
        def save(step,v):
            tmp=safe.with_suffix(".tmp")
            torch.save(dict(model=model.state_dict(),optimizer=opt.state_dict(),
                            rng=torch.get_rng_state(),step=step,seed=seed,validation=v),tmp)
            tmp.replace(safe)
        save(0,start)
        prior=set()
        trigger=0
        trace=[]
        for step,batch in enumerate(samples,1):
            model.train()
            opt.zero_grad()
            loss=torch.nn.functional.cross_entropy(study.scores(model,[enc(t) for t,y in batch]),torch.tensor([y for t,y in batch]))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
            opt.step()
            if step%24 or trigger:
                continue
            v=list(map(sum,assess(val)))
            prior,stop=decision(start,v,prior)
            trace.append(v)
            if stop:
                trigger=step
            elif not prior:
                save(step,v)
        torch.save(model.state_dict(),tag+"end.pt")
        snap=torch.load(safe,weights_only=True)
        model.load_state_dict(snap["model"])
        opt.load_state_dict(snap["optimizer"])
        torch.set_rng_state(snap["rng"])
        assert torch.equal(torch.get_rng_state(),snap["rng"])
        assert all(int(s["step"])==snap["step"] for s in opt.state.values())
        assert list(map(sum,assess(val)))==snap["validation"]
        report[tag]=dict(trace=trace,trigger=trigger,safe=snap["step"],sha=study.checksum(safe))
        print("MICRO",seed,tag+"steps",trigger,snap["step"])
    data=banks()+[list(reading())]+[list(b) for b in zip(*final())]
    for tag in ("base","highend","high","lowend","low"):
        if tag=="base":
            model.load_state_dict(state)
        else:
            rollback=not tag.endswith("end") and report[tag]["trigger"]>0
            path=tag if rollback or tag.endswith("end") else tag+"end"
            saved=torch.load(path+".pt",weights_only=True)
            model.load_state_dict(saved["model"] if rollback else saved)
        hits=assess(data)
        if tag=="base":
            assert hits[:9]==meta["base"]["hits"]
        report[tag+"_hits"]=hits
        print("MICRO",seed,tag,*map(sum,hits),sum(a*b for h in hits[-4:] for a,b in zip(h[::2],h[1::2])))
    Path("report.json").write_text(json.dumps(report))


if __name__=="__main__":
    main(int(sys.argv[1]))

"""Counterfactual warning study. Never train on assessment items."""
from micro52.run import audit,batches,probes,banks,study,reading
from pathlib import Path
import sys,json


def contrast():
    names="Lena Jens Siri Frøydis Øystein Olivia Sander Lars".split()
    verbs="padlet syklet ropte svømte".split()
    for a in names:
        for v in verbs:
            for neg in (False,True):
                text=f"Om kvelden {v} {a}{' ikke' if neg else ''}."
                for reverse in (False,True):
                    q=f"Er det {'feil' if reverse else 'riktig'} at {a} {v}?"
                    yield text+" "+q,int(neg!=reverse)


def monitors():
    direct=probes(False)[0]
    inverse=[(s.replace("Er det sant","Er det usant"),1-y) for s,y in direct]
    alt=[(s.replace("Er det sant","Er det riktig"),y) for s,y in direct]
    rev=[(s.replace("Er det sant","Er det feil"),1-y) for s,y in direct]
    return [direct,inverse,alt,rev]


def validate(seed):
    audit(seed)
    used={s for bank in list(batches(seed,"mix"))+banks()+[list(reading())]+probes(True) for s,y in bank}
    for bank in monitors()+[list(contrast())]:
        texts={s for s,y in bank}
        assert len(texts)==len(bank) and not used&texts
        assert sum(y for s,y in bank)*2==len(bank)
        used.update(texts)
    for rows in zip(*monitors()):
        assert len({s.split(".")[0] for s,y in rows})==1
        assert [y for s,y in rows] in ([0,1,0,1],[1,0,1,0])


def warnings(values,base):
    return [base[i]-values[i]>3 for i in range(4)]+[
        sum(base[i:i+2])-sum(values[i:i+2])>6 for i in (0,2)]


def confusion(trace,i,ref):
    result=[0]*4
    for prev,now in zip(trace,trace[1:]):
        truth=trace[0][ref]-now[ref]>(8 if ref==4 else 6)
        alarm=warnings(prev,trace[0])[i]
        result[(0 if truth else 2)+(0 if alarm else 1)]+=1
    return result


def main(seed):
    import torch
    validate(seed)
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
    diagnostic=monitors()+[banks()[1],list(contrast())]
    report={}
    for rate,tag in ((1e-4,"high"),(3e-5,"low")):
        model.load_state_dict(state)
        torch.manual_seed(seed)
        opt=torch.optim.AdamW(model.parameters(),lr=rate)
        trace=[list(map(sum,assess(diagnostic)))]
        assert trace[0][4]==sum(meta["base"]["hits"][1])
        for step,batch in enumerate(batches(seed,"mix"),1):
            model.train()
            opt.zero_grad()
            loss=torch.nn.functional.cross_entropy(study.scores(model,[enc(t) for t,y in batch]),torch.tensor([y for t,y in batch]))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
            opt.step()
            if step%24==0:
                trace.append(list(map(sum,assess(diagnostic))))
        report[tag]=trace
        print("MICRO",seed,tag+"trace",*[n for r in trace for n in r])
        for ref in (4,5):
            print("MICRO",seed,tag+str(ref),*[r[ref] for r in trace])
            for i in range(6):
                print("MICRO",seed,f"{tag}alarm{ref}{i}",*confusion(trace,i,ref))
    Path("report.json").write_text(json.dumps(report))


if __name__=="__main__":
    main(int(sys.argv[1]))

"""Active clauses alone versus adding passive clauses after 100 steps."""
from selection.run import validation, select
from retention.run import batches, tests, passes
from roles.run import TEST, VERBS, cases, schedule
from semantic import study
from pathlib import Path
import json, sys

NEW = [("kysset","kysset"),("undersøkte","undersøkt"),("spurte","spurt"),("ansatte","ansatt")]


def training(seed,staged):
    for i,(roles,old) in enumerate(zip(schedule(seed,8),batches(seed,True),strict=True)):
        passive = staged and i>=100 and (i//8)%2==1
        start = 8 if passive else 0
        yield [(t,y) for _,t,y in roles[start:start+8]]+old[8:]


def exam(verbs):
    return [(t,y) for v in verbs for a,b in zip(TEST[::2],TEST[1::2])
            for _,t,y in cases(a,b,v)]


def metrics(h):
    assert len(h)%16==0
    result=[]
    for offset in (0,8):
        rows=[h[i:i+8] for i in range(offset,len(h),16)]
        result.extend([sum(sum(r[j::2]) for r in rows) for j in (0,1)])
        result.append(sum(r[j] and r[j+4] for r in rows for j in range(4)))
    return result


def main(seed):
    import torch
    torch.set_num_threads(2)
    model,tok=study.load(seed)
    initial=torch.load("old/varied.pt",weights_only=True)
    cache={}
    def enc(t):
        if t not in cache:
            cache[t]=study.encode(tok,t)
        return cache[t]

    @torch.no_grad()
    def hits(bank):
        model.eval()
        rows=[enc(t) for t,y in bank]
        out=torch.cat([study.scores(model,rows[i:i+16]) for i in range(0,len(rows),16)])
        assert torch.isfinite(out).all()
        model.train()
        return [int(r[y]>r[1-y]) for r,(_,y) in zip(out,bank)]

    report={}
    val=validation()
    for tag in ("active","staged"):
        model.load_state_dict(initial)
        torch.manual_seed(seed)
        opt=torch.optim.AdamW(model.parameters(),lr=0.0001)
        trace={0:[sum(hits(b)) for b in val]}
        torch.save(initial,tag+".pt")
        for i,batch in enumerate(training(seed,tag=="staged"),1):
            logits=study.scores(model,[enc(t) for t,y in batch])
            loss=torch.nn.functional.cross_entropy(logits,torch.tensor([y for _,y in batch]))
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
            opt.step()
            if i%50==0:
                trace[i]=[sum(hits(b)) for b in val]
                if select(trace)==i:
                    torch.save(model.state_dict(),tag+".pt")
        torch.save(model.state_dict(),tag+"-end.pt")
        report[tag]=dict(trace=trace,step=select(trace))
    assert report["active"]["trace"][100]==report["staged"]["trace"][100]
    banks=tests()[:3]+[exam(NEW),exam(VERBS[:4])]
    for tag in ("base","active-end","staged-end","active","staged"):
        model.load_state_dict(initial if tag=="base" else torch.load(tag+".pt",weights_only=True))
        step=report.get(tag,{}).get("step",0 if tag=="base" else 200)
        if tag in ("active","staged"):
            assert [sum(hits(b)) for b in val]==report[tag]["trace"][step]
        data=[hits(b) for b in banks]
        score=list(map(sum,data))
        if tag=="base":
            base=score[:4]
        report.setdefault(tag,{})["hits"]=data
        print("MICRO",seed,tag,step,*score,*metrics(data[3]),int(passes(base,score[:4])))
    Path("grammar.json").write_text(json.dumps(report))


if __name__=="__main__":
    main(int(sys.argv[1]))

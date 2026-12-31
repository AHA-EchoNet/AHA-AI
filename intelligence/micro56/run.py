"""Reproduce 5.4 in fresh processes, with common single-thread scoring."""
import json,sys,subprocess
from pathlib import Path
from micro55.run import study,batches,banks,verify,equal


def main(seed,mode):
    import torch
    torch.set_num_threads(2 if mode=="two" else 1)
    torch.use_deterministic_algorithms(mode!="two")
    model,tok=study.load(seed)
    start=Path("previous/old/varied.pt")
    assert study.checksum(start)==json.loads(Path("previous/micro5.json").read_text())["source"]
    path=Path("saved/low.pt")
    assert study.checksum(path)==json.loads(Path("saved/report.json").read_text())["low"]["sha"]
    saved=torch.load(path,weights_only=True)
    step=saved["step"] or 192
    if mode!="compare":
        model.load_state_dict(torch.load(start,weights_only=True))
        torch.manual_seed(seed)
        model.train()
        opt=torch.optim.AdamW(model.parameters(),lr=3e-5)
        for batch in list(batches(seed,"mix"))[:step]:
            opt.zero_grad()
            z=study.scores(model,[study.encode(tok,t) for t,y in batch])
            loss=torch.nn.functional.cross_entropy(z,torch.tensor([y for t,y in batch]))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
            opt.step()
        torch.save(dict(model=model.state_dict(),optimizer=opt.state_dict(),rng=torch.get_rng_state()),mode+".pt")
        return
    verify(seed)
    old=saved["model"] if saved["step"] else torch.load("saved/lowend.pt",weights_only=True)
    a,b,c=[torch.load(k+".pt",weights_only=True) for k in ("one","again","two")]
    named=set(dict(model.named_parameters()))
    data=banks()
    rows=[study.encode(tok,t) for bank in data for t,y in bank]
    @torch.no_grad()
    def score(w):
        model.load_state_dict(w)
        model.eval()
        z=torch.cat([study.scores(model,rows[i:i+16]) for i in range(0,len(rows),16)])
        assert torch.isfinite(z).all()
        return z
    scores={k:score(w) for k,w in dict(base=torch.load(start,weights_only=True),old=old,one=a["model"],again=b["model"],two=c["model"]).items()}
    report=dict(step=step,exact=equal(a,b),torch=str(torch.__version__),cpu=torch.backends.cpu.get_cpu_capability())
    print("MICRO",seed,"exact",step,int(equal(a,b)),len(rows))
    for key,x,y,u,v in [("repeat",a["model"],b["model"],"one","again"),("threads",a["model"],c["model"],"one","two"),("historical",old,c["model"],"old","two"),("single",old,a["model"],"old","one")]:
        delta=torch.cat([(x[n].double()-y[n].double()).flatten() for n in sorted(named)])
        left,right=scores[u],scores[v]
        result=[delta.numel(),int(delta.count_nonzero()),float(delta.abs().max()),float(delta.square().mean().sqrt()),float((left-right).abs().max()),int((left.argmax(1)!=right.argmax(1)).sum())]
        report[key]=result
        print("MICRO",seed,key,*result)
    truth=torch.tensor([y for t,y in data[1]])
    for k,z in scores.items():
        pred=z[160:320].argmax(1)
        vals=[int((pred[idx::4]==truth[idx::4]).sum()) for idx in range(4)]
        print("MICRO",seed,"neg"+k,*vals)
        report["neg"+k]=vals
    Path("report.json").write_text(json.dumps(report))


if __name__=="__main__":
    if len(sys.argv)==2:
        for mode in ("one","again","two","compare"):
            subprocess.run([sys.executable,__file__,sys.argv[1],mode],check=True)
    else:
        main(int(sys.argv[1]),sys.argv[2])

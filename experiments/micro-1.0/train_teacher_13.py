"""Train isolated Micro weights. Score greedy continuations without supplying targets."""
import argparse
from collections import defaultdict
import json
import random
import torch
from academy_teacher_13 import cases, tokenizer
from academy_norwegian_12 import encode
from aha_tokenizer import BOS, EOS, PAD
from train import Micro, batch, total_loss
from generate import generate


@torch.no_grad()
def evaluate(model,tok,held):
    model.eval()
    groups = defaultdict(list)
    for task,q,answer in held:
        ids = [BOS]+tok.encode(q)
        groups[len(ids)].append((ids,q))
    predictions = {}
    for length,group in groups.items():
        for start in range(0,len(group),32):
            part=group[start:start+32]
            x=torch.tensor([ids for ids,_ in part])
            for _ in range(24):
                logits=model(x)[:,-1].clone()
                logits[:,PAD]=logits[:,BOS]=-torch.inf
                x=torch.cat((x,logits.argmax(1,keepdim=True)),dim=1)
                if (x[:,length:]==EOS).any(dim=1).all():
                    break
            for (_,q),tokens in zip(part,x[:,length:].tolist()):
                if EOS in tokens:
                    raw=b"".join(tok.bytes[i] for i in tokens[:tokens.index(EOS)])
                    predictions[q]=raw.decode("utf8",errors="replace").strip()
                else:
                    predictions[q]="<unfinished>"
    stats=defaultdict(lambda:[0,0])
    for task,q,answer in held:
        keys=[task,"sources_"+str(q.count(":")-1)+"_"+task]
        if task=="Vurder":
            keys.append("label_"+answer)
        for key in keys:
            stats[key][0]+=int(predictions[q]==answer)
            stats[key][1]+=1
    paired=0
    for task,q,answer in held:
        if task=="Vurder" and q.startswith("X varm? A:") and q.count(":")==3:
            a,b=q.split("? ")[1].split(". ")[:2]
            reverse=f"X varm? {b}. {a}. Vurder:"
            paired+=int(predictions[q]==predictions[reverse]==answer)
    stats["both_orders"]=[paired,36]
    demo={}
    for task,q,answer in held:
        if q in ("X varm? A: ja. Vurder:","X varm? B: nei. Vurder:",
                 "X varm? A: ja. B: nei. Vurder:","X varm? A: nei. B: ja. Vurder:",
                 "X varm? A: mener ja. B: tror nei. Vurder:",
                 "X varm? A: ja. B: nei. Forklar:","X varm? A: ja. B: nei. Undersøk:"):
            sample=generate(model,tok,q,count=24,temperature=0)
            demo[q]=[answer,sample["continuation"].strip(),sample["stop"]]
    return dict(stats=stats,demo=demo)


def run(seed):
    torch.set_num_threads(2)
    torch.manual_seed(seed)
    rng=random.Random(seed)
    tok=tokenizer()
    held=list(cases("validation"))
    training=[encode(tok,r,96) for r in cases("train")]
    model=Micro(tok.vocab_size,block=96,width=64,heads=4,layers=2)
    optimizer=torch.optim.AdamW(model.parameters(),lr=0.001)
    for step in range(1,1501):
        model.train()
        rows=rng.choices(training,k=24)
        size=max(len(x) for x,y in rows)
        x,y=batch([(a+[PAD]*(size-len(a)),b+[PAD]*(size-len(b))) for a,b in rows])
        optimizer.zero_grad(set_to_none=True)
        loss=total_loss(model,x,y)/(y!=PAD).sum()
        if not torch.isfinite(loss):
            raise ValueError("Nonfinite loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.0)
        optimizer.step()
        if step in (500,1500):
            result=evaluate(model,tok,held)
            print("TEACHER13 "+json.dumps(dict(seed=seed,steps=step,**result),ensure_ascii=False),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--seed",type=int,choices=(42,73),required=True)
    run(parser.parse_args().seed)

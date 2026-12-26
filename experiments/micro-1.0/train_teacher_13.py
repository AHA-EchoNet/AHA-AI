"""Train isolated Micro weights. Score greedy continuations without supplying targets."""
import argparse
from pathlib import Path
import hashlib
from collections import defaultdict
import json
import random
import torch
from academy_teacher_13 import cases, tokenizer
from academy_norwegian_12 import encode
from aha_tokenizer import BOS, EOS, PAD
from train import Micro, batch, total_loss
from generate import generate, open_model
from academy_dialogue import _model_check


@torch.no_grad()
def evaluate(model,tok,held,raw=False):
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
    if raw:
        return predictions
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
    if any(q.startswith("X varm? A:") and q.count(":")==3 for _,q,_ in held):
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


def export(model,tok,directory,seed,rows=None):
    directory.mkdir(parents=True,exist_ok=True)
    corpus_id=hashlib.sha256(json.dumps(rows if rows is not None else list(cases("train"))+list(cases("extension"))).encode()).hexdigest()
    metadata=dict(mode="demo",corpus_id=corpus_id)
    path=directory/"tokenizer.json"
    path.write_text(json.dumps(dict(**metadata,format="aha-byte-bpe-v1",merges=tok.merges,
        special_ids=dict(bos=BOS,eos=EOS,pad=PAD),vocab_size=tok.vocab_size)),encoding="utf8")
    checkpoint=directory/"micro.pt"
    torch.save(dict(**metadata,config=model.config,state_dict=model.state_dict(),seed=seed,
        tokenizer_sha256=hashlib.sha256(path.read_bytes()).hexdigest()),checkpoint)
    restored,encoder,_=open_model(checkpoint,path)
    assert all(torch.equal(v,restored.state_dict()[k]) for k,v in model.state_dict().items())
    assert tok.merges==encoder.merges
    return restored,encoder


def run(seed,directory):
    torch.set_num_threads(2)
    torch.manual_seed(seed)
    rng=random.Random(seed)
    tok=tokenizer()
    held=list(cases("validation"))
    training=[encode(tok,r,96) for r in cases("train")]
    model=Micro(tok.vocab_size,block=96,width=64,heads=4,layers=2)
    optimizer=torch.optim.AdamW(model.parameters(),lr=0.001)
    extra=[encode(tok,r,96) for r in cases("extension")]
    for step in range(1,2001):
        model.train()
        rows=(rng.choices(training,k=24) if step<=1500 else
              rng.choices(training,k=12)+rng.choices(extra,k=12))
        size=max(len(x) for x,y in rows)
        x,y=batch([(a+[PAD]*(size-len(a)),b+[PAD]*(size-len(b))) for a,b in rows])
        optimizer.zero_grad(set_to_none=True)
        loss=total_loss(model,x,y)/(y!=PAD).sum()
        if not torch.isfinite(loss):
            raise ValueError("Nonfinite loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.0)
        optimizer.step()
        if step in (500,1500,2000):
            result=evaluate(model,tok,held)
            print("TEACHER13 "+json.dumps(dict(seed=seed,steps=step,**result),ensure_ascii=False),flush=True)


        if step==1500:
            before=evaluate(model,tok,list(cases("reserved")))["stats"]
    model,tok=export(model,tok,directory,seed)
    def predict(prompt):
        return generate(model,tok,prompt,count=16,temperature=0)
    gate={label:_model_check(pos,neg,label,predict,lambda p:len(tok.encode(p))+17<=96)
          for pos,neg,label in [(True,False,"støtte"),(False,True,"motstand"),(True,True,"konflikt")]}
    stress=evaluate(model,tok,list(cases("stress")))["stats"]
    after=evaluate(model,tok,list(cases("reserved")))["stats"]
    print("RESERVED13 "+json.dumps(dict(before=before,after=after),ensure_ascii=False),flush=True)
    report=dict(seed=seed,gate=gate,validation=result,stress=stress,before=before,after=after)
    (directory/"evaluation.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print("RELOAD13 "+json.dumps(dict(seed=seed,gate=gate,stress=stress),ensure_ascii=False),flush=True)


def assess_paragraphs(model,tok,rows):
    predictions=evaluate(model,tok,rows,raw=True)
    scores={}
    for task,q,expected in rows:
        for key in ([task,expected] if task=="Vurder" else [task]):
            tally=scores.setdefault(key,[0,0])
            tally[0]+=int(predictions[q]==expected)
            tally[1]+=1
    claims=[(q,v) for task,q,v in rows if task=="Vurder"]
    for key,changing in [("reversal",True),("stable",False)]:
        matches=[predictions[q]==v and predictions[p]==w
                 for (q,v),(p,w) in zip(claims[::2],claims[1::2]) if (v!=w)==changing]
        scores[key]=[sum(matches),len(matches)]
    return scores


def run_paragraphs(seed,directory):
    from academy_teacher_13 import paragraphs, paragraph_tokenizer, free_probes
    torch.set_num_threads(2)
    torch.manual_seed(seed)
    rng=random.Random(seed)
    train=list(paragraphs("train"))
    tok=paragraph_tokenizer(train)
    data=[encode(tok,row,160) for row in train]
    model=Micro(tok.vocab_size,block=160,width=64,heads=4,layers=2)
    optimizer=torch.optim.AdamW(model.parameters(),lr=0.001)
    for step in range(1,2001):
        model.train()
        rows=rng.choices(data,k=24)
        size=max(len(x) for x,y in rows)
        x,y=batch([(a+[PAD]*(size-len(a)),b+[PAD]*(size-len(b))) for a,b in rows])
        optimizer.zero_grad(set_to_none=True)
        loss=total_loss(model,x,y)/(y!=PAD).sum()
        if not torch.isfinite(loss):
            raise ValueError("Nonfinite loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.0)
        optimizer.step()
    model,tok=export(model,tok,directory,seed,train)
    report={"seed":seed,"training":len(data),"steps":step}
    for split in ("mix","new"):
        report[split]=assess_paragraphs(model,tok,list(paragraphs(split)))
    probes=[]
    for _,q,v in free_probes():
        output=generate(model,tok,q,count=24,temperature=0)
        prediction=output["continuation"].strip()
        probes.append(dict(prompt=q,expected=v,actual=prediction,
                          correct=output["stop"]=="eos" and prediction==v))
    report["probes"]=probes
    (directory/"evaluation.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print("PARAGRAPH13 "+json.dumps(report,ensure_ascii=False),flush=True)


def run_hybrid(seed,directory):
    from academy_teacher_13 import paragraphs,parse_paragraph,readings,combine,paragraph_tokenizer,free_probes
    torch.set_num_threads(2)
    torch.manual_seed(seed)
    rng=random.Random(seed)
    train=list(readings())
    tok=paragraph_tokenizer(train)
    data=[encode(tok,row,96) for row in train]
    model=Micro(tok.vocab_size,block=96,width=64,heads=4,layers=2)
    optimizer=torch.optim.AdamW(model.parameters(),lr=0.001)
    for step in range(600):
        rows=rng.choices(data,k=16)
        size=max(len(x) for x,y in rows)
        x,y=batch([(a+[PAD]*(size-len(a)),b+[PAD]*(size-len(b))) for a,b in rows])
        optimizer.zero_grad(set_to_none=True)
        loss=total_loss(model,x,y)/(y!=PAD).sum()
        if not torch.isfinite(loss):
            raise ValueError("Nonfinite loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.0)
        optimizer.step()
    model,tok=export(model,tok,directory,seed,train)
    cache={}
    def predict(q):
        parsed=parse_paragraph(q)
        if not parsed:
            return None
        claim,a,b=parsed
        for clause in (a,b):
            if clause not in cache:
                output=generate(model,tok,clause+". Tolk:",count=12,temperature=0)
                cache[clause]=(output["continuation"].strip() if output["valid_utf8"]
                               and output["stop"]=="eos" else None)
        return combine(claim,[cache[a],cache[b]])
    report={"seed":seed,"free_abstentions":sum(predict(q) is None for _,q,v in free_probes())}
    for split in ("mix","new"):
        scores=defaultdict(lambda:[0,0])
        outcomes=[]
        for task,q,v in paragraphs(split):
            if task!="Vurder":
                continue
            output=predict(q)
            ok=output is not None and output[0]==v
            outcomes.append((v,ok))
            for key in ("all",v):
                scores[key][0]+=int(ok)
                scores[key][1]+=1
            scores["abstain"][0]+=int(output is None)
            scores["abstain"][1]+=1
        for (a,x),(b,y) in zip(outcomes[::2],outcomes[1::2]):
            key="reversal" if a!=b else "stable"
            scores[key][0]+=int(x and y)
            scores[key][1]+=1
        report[split]=scores
    from academy_teacher_13 import fresh_readings
    fresh=defaultdict(lambda:[0,0])
    for _,q,label in fresh_readings():
        r=generate(model,tok,q,count=12,temperature=0)
        fresh[label][0]+=int(r["stop"]=="eos" and r["continuation"].strip()==label)
        fresh[label][1]+=1
    report["fresh"]=fresh
    print("HYBRID13 "+json.dumps(report,ensure_ascii=False),flush=True)
    report["readings"]=cache
    (directory/"evaluation.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--seed",type=int,choices=(42,73),required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--paragraphs",action="store_true")
    parser.add_argument("--hybrid",action="store_true")
    args=parser.parse_args()
    (run_hybrid if args.hybrid else run_paragraphs if args.paragraphs else run)(args.seed,args.out)

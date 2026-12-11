"""Synthetic diagnostic of Micro representations, not a deployed classifier.

Compare a direct relation head with incoming-only and shuffled-label controls.
No A/B instructions, external model, generated insights or canonical writes.
"""
import argparse
import hashlib
import json
import random
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F
from dialectical_finetune import load_cases, TRAINING
from dialectical_probe import CORPUS
from dialectical_evidence import EVIDENCE,evidence_cases,claims_only,evidence_metrics
from dialectical_alignment import ALIGNMENT,ALIGNMENT_ARMS,alignment_cases,ablate,alignment_metrics,training_batch
from generate import open_model
from aha_tokenizer import BOS, PAD

ARMS=("pair","incoming_only","shuffled","pair_matched","incoming_matched","interaction","interaction_matched",*ALIGNMENT_ARMS)
INTERACTION_ARMS=("interaction","interaction_matched")
SEEDS=(42,73)
CROSSED=CORPUS.with_name("dialectical-crossed-cases.json")
CROSSED_TRAINING=CORPUS.with_name("dialectical-crossed-training.json")

def side(s):
    return "Kilde: "+" ".join(s["sentences"])+"\nPåstand: "+s["claim"]

def text_for(case, incoming_only=False):
    incoming="Nytt materiale:\n"+side(case["incoming"])
    return incoming if incoming_only else "Tidligere materiale:\n"+side(case["prior"])+"\n"+incoming

def rows_for(cases, tok, block, arm):
    rows=[]
    for original in cases:
        c=ablate(original,arm)
        if arm in INTERACTION_ARMS:
            left=[BOS]+tok.encode("Tidligere materiale:\n"+side(c["prior"]))
            right=[BOS]+tok.encode("Nytt materiale:\n"+side(c["incoming"]))
            if left.count(BOS)!=1 or right.count(BOS)!=1 or min(len(left),len(right))<2:
                raise ValueError("Invalid side encoding")
            ids=left+right
        else:
            ids=[BOS]+tok.encode(text_for(c,arm in ("incoming_only","incoming_matched")))
        if len(ids)>block:
            raise ValueError("No truncation permitted")
        rows.append((c["id"],ids,int(c["worth_review"])))
    return rows

def crossed_cases(existing, path=CROSSED):
    data=json.loads(path.read_text(encoding="utf-8"))
    if data.get("format")!="aha-dialectical-crossed-v1" or data.get("mode")!="synthetic":
        raise ValueError("Synthetic crossed fixture required")
    known={s["claim"].strip().casefold() for split in existing for case in split for s in (case["prior"],case["incoming"])}
    groups=data["groups"]
    if len(groups)!=6 or len({g["id"] for g in groups})!=6:
        raise ValueError("Expected six distinct contrast groups")
    rows=[]
    for g in groups:
        if set(g)!={"id","prior","incoming"} or len(g["prior"])!=2 or len(g["incoming"])!=2:
            raise ValueError("Invalid crossed group")
        for s in g["prior"]+g["incoming"]:
            key=s["claim"].strip().casefold()
            if not key or key in known or len(s["sentences"])!=2:
                raise ValueError("Repeated claim or incomplete source")
            known.add(key)
        for p in range(2):
            for i in range(2):
                rows.append({"id":f'{g["id"]}:{p}:{i}',"prior":g["prior"][p],
                             "incoming":g["incoming"][i],"worth_review":p!=i})
    return rows

def crossed_metrics(result):
    groups={}
    for row in result["predictions"]:
        group,p,i=row["id"].split(":")
        key=(int(p),int(i))
        target=key[0]!=key[1]
        if key not in [(0,0),(0,1),(1,0),(1,1)] or row["expected"]!=target or key in groups.setdefault(group,{}):
            raise ValueError("Invalid contrast predictions")
        groups[group][key]=row
    if any(len(g)!=4 for g in groups.values()):
        raise ValueError("Incomplete crossed group")
    pairs=[(g[(0,i)],g[(1,i)]) for g in groups.values() for i in range(2)]
    return {**result,"contrast_groups":len(groups),
            "all_four_correct":sum(all(r["prediction"]==r["expected"] for r in g.values()) for g in groups.values()),
            "both_priors_correct":sum(all(r["prediction"]==r["expected"] for r in pair) for pair in pairs),
            "same_incoming_pairs":len(pairs)}

def shuffled_labels(rows, seed):
    labels=[r[2] for r in rows]
    changed=labels[:]
    rng=random.Random(seed)
    # Preserve balance and exactly half the original labels: deliberately
    # uninformative control, not an accidental identical/inverted target.
    positive=[i for i,y in enumerate(labels) if y==1]
    negative=[i for i,y in enumerate(labels) if y==0]
    if len(positive)!=len(negative) or len(positive)%2:
        raise ValueError("Expected even balanced training classes")
    for i in rng.sample(positive,len(positive)//2)+rng.sample(negative,len(negative)//2):
        changed[i]=1-changed[i]
    return [(r[0],r[1],y) for r,y in zip(rows,changed)]

class Readout(nn.Module):
    def __init__(self, model):
        super().__init__()
        self.micro=model
        self.head=nn.Linear(model.config["width"],2)
    def forward(self, ids, lengths):
        h=self.micro.features(ids)
        mask=torch.arange(ids.shape[1],device=ids.device)[None,:]<lengths[:,None]
        pooled=(h*mask.unsqueeze(-1)).sum(1)/lengths[:,None]
        return self.head(pooled)

def split_pair_batch(ids, lengths):
    left,right=[],[]
    for row,length in zip(ids.tolist(),lengths.tolist()):
        seq=row[:length]
        starts=[i for i,v in enumerate(seq) if v==BOS]
        if len(starts)!=2 or starts[0]!=0 or starts[1]<2 or length-starts[1]<2:
            raise ValueError("Expected exactly two nonempty sides")
        cut=starts[1]
        left.append(seq[:cut])
        right.append(seq[cut:])
    def pack(seqs):
        n=max(map(len,seqs))
        return (torch.tensor([r+[PAD]*(n-len(r)) for r in seqs],dtype=torch.long,device=ids.device),
                torch.tensor([len(r) for r in seqs],dtype=torch.long,device=ids.device))
    return pack(left),pack(right)

class InteractionReadout(nn.Module):
    """Experimental shared encoder and directional relation readout."""
    def __init__(self, model):
        super().__init__()
        self.micro=model
        width=model.config["width"]
        self.head=nn.Sequential(nn.Linear(5*width,width),nn.GELU(),nn.LayerNorm(width),nn.Linear(width,2))
    def pool(self, ids, lengths):
        h=self.micro.features(ids)
        mask=torch.arange(ids.shape[1],device=ids.device)[None,:]<lengths[:,None]
        return (h*mask.unsqueeze(-1)).sum(1)/lengths[:,None]
    def forward(self, ids, lengths):
        left,right=split_pair_batch(ids,lengths)
        a,b=self.pool(*left),self.pool(*right)
        return self.head(torch.cat([a,b,b-a,(b-a).abs(),a*b],dim=-1))

def batch(rows):
    lengths=torch.tensor([len(r[1]) for r in rows],dtype=torch.long)
    ids=torch.tensor([r[1]+[PAD]*(int(lengths.max())-len(r[1])) for r in rows],dtype=torch.long)
    return ids,lengths,torch.tensor([r[2] for r in rows],dtype=torch.long)

def metrics(rows, predictions):
    if len(rows)!=len(predictions) or not rows or any(p not in (0,1,None) for p in predictions):
        raise ValueError("Invalid predictions")
    y=[r[2] for r in rows]
    positives=sum(y);negatives=len(y)-positives
    if not positives or not negatives:
        raise ValueError("Both classes required")
    tp=sum(a==1 and b==1 for a,b in zip(y,predictions))
    tn=sum(a==0 and b==0 for a,b in zip(y,predictions))
    return {"cases":len(y),"correct":tp+tn,"balanced_accuracy":(tp/positives+tn/negatives)/2,
            "true_positive":tp,"true_negative":tn,
            "false_positive":sum(a==0 and b==1 for a,b in zip(y,predictions)),
            "false_negative":sum(a==1 and b==0 for a,b in zip(y,predictions)),
            "unanswered":predictions.count(None),
            "predictions":[{"id":r[0],"expected":a,"prediction":b} for r,a,b in zip(rows,y,predictions)]}

@torch.no_grad()
def evaluate(model, rows):
    model.eval()
    predictions=[]
    for i in range(0,len(rows),4):
        ids,lengths,_=batch(rows[i:i+4])
        scores=model(ids,lengths)
        predictions.extend(int(s.argmax()) if torch.isfinite(s).all() and s[0]!=s[1] else None for s in scores)
    return metrics(rows,predictions)

def run_arm(checkpoint, tokenizer, cases, arm, seed, steps):
    torch.manual_seed(seed)
    base,tok,meta=open_model(checkpoint,tokenizer)
    if meta["mode"]!="demo":
        raise ValueError("Synthetic checkpoint required")
    torch.manual_seed(seed)
    model=InteractionReadout(base) if arm in INTERACTION_ARMS else Readout(base)
    block=base.config["block"]
    train,val,dev=[rows_for(c,tok,block,arm) for c in cases]
    contrast=rows_for(crossed_cases(cases),tok,block,arm)
    heldout=crossed_cases(cases)
    matched_cases=crossed_cases([*cases,heldout],CROSSED_TRAINING)
    matched=rows_for(matched_cases,tok,block,arm)
    evidence=evidence_cases([*cases,heldout,matched_cases])
    evidence_full=rows_for(evidence,tok,block,arm)
    evidence_claims=rows_for(claims_only(evidence),tok,block,arm)
    alignment=rows_for(alignment_cases([*cases,heldout,matched_cases,evidence]),tok,block,arm)
    fitted=shuffled_labels(train,seed) if arm=="shuffled" else train
    before=evaluate(model,val)
    optimizer=torch.optim.AdamW(model.parameters(),lr=0.0003)
    rng=random.Random(seed)
    groups=[[r for r in fitted if r[2]==y] for y in (0,1)]
    losses=[]
    matched_groups=[matched[i:i+4] for i in range(0,len(matched),4)]
    alignment_groups=[alignment[i:i+4] for i in range(0,len(alignment),4)]
    counts={"ordinary":0,"matched":0,"alignment":0}
    for step in range(steps):
        model.train()
        selected,kind=training_batch(step,rng,groups,matched_groups,alignment_groups,arm)
        counts[kind]+=1
        ids,lengths,y=batch(selected)
        optimizer.zero_grad(set_to_none=True)
        loss=F.cross_entropy(model(ids,lengths),y)
        if not torch.isfinite(loss):
            raise RuntimeError("Nonfinite loss")
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(),1.0)
        optimizer.step()
        losses.append(float(loss.detach()))
    return {"arm":arm,"seed":seed,"steps":steps,"architecture":"shared_side_interaction" if arm in INTERACTION_ARMS else "joint_mean_pool",
            "trainable_parameters":sum(p.numel() for p in model.parameters() if p.requires_grad),"validation_before":before,
            "training_after":evaluate(model,train),"fit_targets_after":evaluate(model,fitted),
            "matched_training_after":crossed_metrics(evaluate(model,matched)),
            "matched_training_steps":counts["matched"],"training_step_counts":counts,
            "alignment_training_after":alignment_metrics(evaluate(model,alignment)),
            "validation_after":evaluate(model,val),"development_after":evaluate(model,dev),
            "crossed_after":crossed_metrics(evaluate(model,contrast)),
            "evidence_after":evidence_metrics(evaluate(model,evidence_full)),
            "evidence_claim_only_after":evidence_metrics(evaluate(model,evidence_claims)),
            "mean_first_ten_loss":sum(losses[:10])/len(losses[:10]),
            "mean_last_ten_loss":sum(losses[-10:])/len(losses[-10:])}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkpoint",type=Path)
    p.add_argument("tokenizer",type=Path)
    p.add_argument("--steps",type=int,default=150)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--arms",nargs="+",choices=ARMS,default=ARMS)
    a=p.parse_args()
    if not 1<=a.steps<=300 or a.out.exists():
        raise ValueError("Choose 1..300 steps and a new output")
    torch.set_num_threads(2)
    cases=load_cases()
    runs=[]
    if len(set(a.arms))!=len(a.arms):
        raise ValueError("Duplicate experiment arm")
    for seed in SEEDS:
        for arm in a.arms:
            r=run_arm(a.checkpoint,a.tokenizer,cases,arm,seed,a.steps)
            runs.append(r)
            print("DIALECTICAL_READOUT_ARM "+json.dumps({**r,
                  **{k:{n:v for n,v in r[k].items() if n!="predictions"} for k in
                     ("training_after","fit_targets_after","validation_before","validation_after","development_after","crossed_after","matched_training_after","evidence_after","evidence_claim_only_after","alignment_training_after")}},ensure_ascii=False),flush=True)
    report={"format":"aha-micro-dialectical-readout-v1","mode":"synthetic",
            "training_cases":len(cases[0]),"validation_cases":len(cases[1]),"development_cases":len(cases[2]),
            "training_sha256":hashlib.sha256(TRAINING.read_bytes()).hexdigest(),
            "development_sha256":hashlib.sha256(CORPUS.read_bytes()).hexdigest(),
            "crossed_sha256":hashlib.sha256(CROSSED.read_bytes()).hexdigest(),
            "crossed_cases":24,"crossed_groups":6,
            "matched_training_sha256":hashlib.sha256(CROSSED_TRAINING.read_bytes()).hexdigest(),
            "matched_training_cases":24,"matched_training_groups":6,
            "evidence_sha256":hashlib.sha256(EVIDENCE.read_bytes()).hexdigest(),
            "evidence_cases":16,"evidence_pairs":8,
            "alignment_training_sha256":hashlib.sha256(ALIGNMENT.read_bytes()).hexdigest(),
            "alignment_training_cases":24,"alignment_training_groups":6,"selected_arms":list(a.arms),"evidence_claim_ablation_is_distribution_shift":True,
            "checkpoint_sha256":hashlib.sha256(a.checkpoint.read_bytes()).hexdigest(),
            "runs":runs,"independent_holdout_verified":False,"semantic_synthesis_verified":False,
            "external_model_calls":0,"canonical_write":False}
    with a.out.open("x",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2)

if __name__=="__main__":
    main()

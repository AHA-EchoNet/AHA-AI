"""Training-only crossed hypothesis/evidence pairs. No private data."""
import json
from pathlib import Path
from dialectical_evidence import norm
ALIGNMENT=Path(__file__).resolve().parents[1]/"insight-bridge"/"dialectical-alignment-training.json"
ALIGNMENT_ARMS=("pair_evidence","pair_evidence_sources","pair_evidence_claims")

def alignment_cases(existing,path=ALIGNMENT):
    data=json.loads(path.read_text(encoding="utf-8"))
    if data.get("format")!="aha-dialectical-alignment-v1" or data.get("mode")!="synthetic":
        raise ValueError("Synthetic alignment fixture required")
    known={norm(s["claim"]) for split in existing for c in split for s in (c["prior"],c["incoming"])}
    groups=data["groups"]
    if len(groups)!=6 or len({g["id"] for g in groups})!=6:
        raise ValueError("Expected six alignment groups")
    out=[]
    for g in groups:
        if set(g)!={"id","prior","claims","sources"} or ":" in g["id"] or len(g["claims"])!=2 or len(g["sources"])!=2:
            raise ValueError("Invalid alignment group")
        for claim in [g["prior"]["claim"],*g["claims"]]:
            k=norm(claim)
            if not k or k in known:
                raise ValueError("Repeated claim")
            known.add(k)
        for src in [g["prior"]["sentences"],*g["sources"]]:
            if not isinstance(src,list) or len(src)!=2 or any(not isinstance(s,str) or not s.strip() for s in src):
                raise ValueError("Invalid source")
        if list(map(norm,g["sources"][0]))==list(map(norm,g["sources"][1])):
            raise ValueError("Identical source alternatives")
        for h in range(2):
            for e in range(2):
                out.append({"id":f'{g["id"]}:{h}:{e}',"prior":g["prior"],
                            "incoming":{"claim":g["claims"][h],"sentences":g["sources"][e]},
                            "worth_review":h==e})
    return out

def ablate(case,arm):
    if arm=="pair_evidence_sources":
        return {**case,**{k:{**case[k],"claim":""} for k in ("prior","incoming")}}
    if arm=="pair_evidence_claims":
        return {**case,**{k:{**case[k],"sentences":[]} for k in ("prior","incoming")}}
    return case

def alignment_metrics(result):
    groups={}
    for row in result["predictions"]:
        group,h,e=row["id"].split(":")
        key=(int(h),int(e))
        if key not in ((0,0),(0,1),(1,0),(1,1)) or row["expected"]!=int(h==e) or key in groups.setdefault(group,{}):
            raise ValueError("Invalid alignment prediction")
        groups[group][key]=row
    if not groups or any(len(g)!=4 for g in groups.values()):
        raise ValueError("Incomplete alignment group")
    return {**result,"groups":len(groups),"all_four_correct":sum(all(r["prediction"]==r["expected"] for r in g.values()) for g in groups.values())}

def training_batch(step, rng, original, matched, alignment, arm):
    # All arms consume four examples per step. Evidence arms replace half
    # the ordinary batches, retaining matched context on alternate steps.
    if arm in ALIGNMENT_ARMS:
        if step%4 in (0,2):
            return rng.choice(alignment),"alignment"
        if step%4==1:
            return rng.choice(matched),"matched"
    elif arm in ("pair_matched","incoming_matched","interaction_matched") and step%2==0:
        return rng.choice(matched),"matched"
    return rng.sample(original[0],2)+rng.sample(original[1],2),"ordinary"

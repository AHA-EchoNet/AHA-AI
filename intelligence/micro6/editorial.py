"""Prepare review work in parallel. Only metadata goes into the training manifest."""
import json,sys,re,hashlib
from pathlib import Path
from collections import Counter
from places import fields,pieces


def scan(root):
    root=Path(root).resolve()/"data"
    seen=set()
    for p in json.loads((root/"places/manifest.json").read_text())["files"]:
        path=(root/p).resolve()
        if not path.is_relative_to(root/"places"):
            raise ValueError(p)
        d=json.loads(path.read_text())
        if d["id"] in seen:
            raise ValueError("duplicate place")
        seen.add(d["id"])
        text={k:list(pieces(v)) for k,v in fields(d).items()}
        count=sum(len(t.split()) for bank in text.values() for t in bank)
        status="missing" if not count else "review_short" if count<60 else "review"
        yield dict(id=d["id"],path="data/"+p,words=count,status=status,
                   sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def freeze(rows,revision,approvals,*,split="train"):
    if split not in ("train","test"):
        raise ValueError("split")
    if not re.fullmatch("[0-9a-f]{40}",revision):
        raise ValueError("revision")
    result=[]
    for row in rows:
        a=approvals.get(row["id"],{})
        if (row["words"] and a.get("sha256")==row["sha256"] and
            all(a.get(k) is True for k in ("editorial","sources","rights","privacy","overlap")) and
            a.get("split")==split and a.get("reviewer")):
            result.append(dict(row,reviewer=a["reviewer"]))
    return {"revision":revision,"items":result}


if __name__=="__main__":
    rows=sorted(scan(sys.argv[1]),key=lambda r:(r["words"],r["id"]))
    # Metadata queue only. The source checkout must be rescanned before freezing.
    print(json.dumps(dict(revision=sys.argv[2],counts=Counter(r["status"] for r in rows),
                          first=[{k:v for k,v in r.items() if k!="sha256"} for r in rows[:15]]),indent=2))

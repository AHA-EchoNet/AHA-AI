"""Local diagnostics only. No source text in output and no approval writes."""
import json
import sys
from pathlib import Path
from collections import Counter
from train_places import digest, protect_holdout
from editorial import scan
from reviewed90 import ready, FLAGS


def checklist(root,review):
    pairs,approvals = review["pairs"],review["approvals"]
    _,gate = ready(root,review)
    protect_holdout(approvals,pairs)
    sources = {r["id"]:r for r in scan(root)}
    items = []
    counts = Counter()
    for key,pair in sorted(pairs.items()):
        a = approvals[key]
        flags = [k for k in FLAGS if a.get(k) is not True]
        if not isinstance(a.get("reviewer"),str) or not a["reviewer"].strip():
            flags.append("reviewer")
        if key not in sources:
            flags.append("missing_source")
        elif a.get("sha256")!=sources[key]["sha256"]:
            flags.append("changed_source")
        if a.get("pair_sha256")!=digest(json.dumps(pair,sort_keys=True).encode()):
            flags.append("changed_pair")
        counts[a["split"]] += 1
        items.append(dict(id=key,split=a["split"],pending=flags))
    return dict(status=gate["status"],revision=review["revision"],splits=dict(counts),items=items)


if __name__=="__main__":
    print(json.dumps(checklist(sys.argv[1],json.loads(Path(sys.argv[2]).read_text())),indent=2))

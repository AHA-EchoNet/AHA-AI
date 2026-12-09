"""Count candidate files from pinned GitHub tree metadata, without fetching source text."""
import argparse
import json
import re
from pathlib import Path

PATTERNS={
    "Paradispartiet/History-Go":r"^data/(places|fagverk|quiz|quizcards)/.+\.json$",
    "EchoNetAHA/AHA-EchoNet":r"^knowledge/(sprakbibliotek|klisjebibliotek)/.+\.(?:json|md)$",
    "Paradispartiet/Skrivekunstakademiet":r"^fag/(skrivekunst|retorikk|journalistikk|avistegning|historieskriving|klisjefangeriet)/.+\.md$",
}


def count_tree(doc, repo, revision):
    if repo not in PATTERNS or not re.fullmatch(r"[0-9a-f]{40}",revision):
        raise ValueError("Unsupported repository or unpinned revision")
    if doc.get("truncated") is not False:
        raise ValueError("Incomplete tree; enumerate subtrees first")
    if not re.fullmatch(r"[0-9a-f]{40}",doc["sha"]):
        raise ValueError("Invalid tree SHA")
    groups={}
    seen=set()
    for row in doc["tree"]:
        if row["type"]!="blob":
            continue
        m=re.fullmatch(PATTERNS[repo],row["path"])
        if not m:
            continue
        if row["path"] in seen or type(row.get("size")) is not int or row["size"]<0:
            raise ValueError("Duplicate path or invalid blob size")
        seen.add(row["path"])
        g=groups.setdefault(m[1],{"files":0,"bytes":0})
        g["files"]+=1
        g["bytes"]+=row["size"]
    return {"repo":repo,"revision":revision,"tree":doc["sha"],"truncated":False,
            "groups":dict(sorted(groups.items()))}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("tree",type=Path)
    p.add_argument("--repo",required=True,choices=tuple(PATTERNS))
    p.add_argument("--revision",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    result=count_tree(json.loads(a.tree.read_text(encoding="utf-8")),a.repo,a.revision)
    with a.out.open("x",encoding="utf-8") as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
        f.write("\n")


if __name__=="__main__":
    main()

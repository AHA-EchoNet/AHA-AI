"""Locate common 12-word sequences without exporting source text."""
from collections import Counter
import json
import sys

from catalog import Snapshot
from editorial import scan
from places import windows


def locate(rows, limit=10):
    counts = Counter()
    first = {}
    for ref, paragraph in rows:
        for pos, key in enumerate(windows(paragraph)):
            if key not in first:
                first[key] = [dict(ref, offset=pos)]
            hits = first[key]
            if hits[-1]["paragraph_id"] == ref["paragraph_id"]:
                continue
            hits.append(dict(ref, offset=pos))
    # Keep one example per identical set of affected paragraphs.
    groups = {}
    for key, hits in first.items():
        if len(hits) < 2:
            continue
        ids = tuple(h["paragraph_id"] for h in hits)
        counts[ids] += 1
        groups.setdefault(ids, (key, hits))
    result = []
    for ids in sorted(groups, key=lambda x: (-len(x), -counts[x], x))[:limit]:
        key, hits = groups[ids]
        result.append(dict(digest=key.hex(), paragraphs=len(ids),
                           shared_windows=counts[ids], examples=hits[:2]))
    return result


def source(hg, subject):
    number = 0
    for chapter in subject["chapters"]:
        path = chapter["file"]
        for module in hg.load(path).get("moduleFiles") or [path]:
            for i, section in enumerate(hg.load(module)["sections"]):
                for j, p in enumerate(section["paragraphs"]):
                    yield dict(file=module, section=i, paragraph=j, paragraph_id=number), p
                    number += 1


def report(root):
    hg = Snapshot(root)
    subjects = hg.load("data/fagverk/fagverk_registry.json")["subjects"]
    hg.read("data/places/manifest.json")
    pending = []
    for r in scan(root):
        hg.read(r["path"])
        if r["words"] < 60:
            pending.append([r["words"], r["id"]])
    return dict(revision=hg.rev, training=False, places=sorted(pending),
                repeats={k:locate(source(hg, subjects[k])) for k in ("film_tv","historie")})


if __name__ == "__main__":
    print(json.dumps(report(sys.argv[1]), indent=2, ensure_ascii=False))

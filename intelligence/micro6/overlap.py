"""Aggregate exact and partial repeats. No text in output."""
import hashlib
import json
import re
import sys
from collections import Counter

from catalog import Snapshot, prompts, quiz_refs
from places import fields, normalize, pieces


def blocks(hg, aha, by_subject=False):
    registry = hg.load("data/fagverk/fagverk_registry.json")
    for name, subject in registry["subjects"].items():
        for chapter in subject["chapters"]:
            path = chapter["file"]
            for module in hg.load(path).get("moduleFiles") or [path]:
                for section in hg.load(module)["sections"]:
                    for t in section["paragraphs"]:
                        yield (name if by_subject else "subjects"), t
    if by_subject:
        return
    for f in sorted(hg.load("data/places/manifest.json")["files"]):
        for value in fields(hg.load("data/" + f)).values():
            for t in pieces(value):
                yield "places", t
    for f in sorted(set(hg.load("data/people/manifest.json")["files"])):
        doc = hg.load("data/" + f)
        for card in doc if isinstance(doc, list) else [doc]:
            for k in ("desc", "popupDesc"):
                for t in pieces(card.get(k)):
                    yield "people", t
    for f in sorted(set(quiz_refs(hg))):
        for q in prompts(hg.load(f)):
            yield "quiz", q
    for f in sorted(aha.files):
        if re.match(r"akademi/skrivekunst/(fag|fordypning|kapittelverksted|spesialist|verksted)/.*\.md$", f):
            for line in aha.read(f).splitlines():
                if not line.lstrip().startswith(("#", "|", "!", "```")):
                    yield "academy", re.sub(r"^\s*(?:[-*]|\d+[.)])\s+", "", line)
    for f in sorted(set(hg.load("data/leksikon/sprak/manifest.json")["place_files"].values())):
        for entry in hg.load(f)["entries"]:
            for t in pieces(entry.get("meaning")):
                yield "local_meanings", t
    for entry in aha.load("knowledge/sprakbibliotek/intake.nb.json")["entries"]:
        if entry["status"] == "kildekontrollert":
            for t in pieces(entry.get("meaning")):
                yield "library_meanings", t


def measure(rows):
    seen = {}
    spans = set()
    earlier = set()
    current = None
    banks = {}
    for bank, text in rows:
        if current != bank:
            if bank in banks:
                raise ValueError("Group blocks by bank")
            earlier.update(spans)
            current = bank
        tokens = tuple(re.findall(r"[^\W_]+", normalize(text).casefold()))
        if not tokens:
            continue
        c = banks.setdefault(bank, Counter())
        c["raw"] += len(tokens)
        if tokens in seen:
            c["same" if seen[tokens] == bank else "other"] += len(tokens)
            continue
        seen[tokens] = bank
        keys = []
        covered = 0
        end = cross_end = cross = 0
        for i in range(len(tokens)-11):
            key = hashlib.blake2b(" ".join(tokens[i:i+12]).encode(), digest_size=16).digest()
            keys.append(key)
            if key in earlier:
                cross += i+12-max(i,cross_end)
                cross_end = i+12
            if key in spans:
                covered += i+12-max(i,end)
                end = i+12
        spans.update(keys)
        c["partial_same"] += covered-cross
        c["partial_other"] += cross
        c["remaining"] += len(tokens)-covered
    total = sum(banks.values(), Counter())
    return dict(order=list(banks), banks=banks, total=total)


if __name__ == "__main__":
    hg, aha = map(Snapshot, sys.argv[1:])
    report = measure(blocks(hg, aha))
    report["subject_detail"] = measure(blocks(hg, aha, True))
    report.update(history_go=hg.rev, aha_echonet=aha.rev, training=False)
    print(json.dumps(report, indent=2))

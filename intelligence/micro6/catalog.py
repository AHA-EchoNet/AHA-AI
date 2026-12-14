"""Micro 6.5. Aggregate metadata only, from pinned, clean source files."""
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from places import normalize, pieces


class Snapshot:
    def __init__(self, root):
        self.root = Path(root).resolve()
        def git(*args):
            return subprocess.check_output(["git", "-C", str(self.root), *args])
        self.rev = git("rev-parse", "HEAD").decode().strip()
        self.files = {}
        for row in git("ls-tree", "-rz", self.rev).split(b"\0"):
            if row:
                info, path = row.split(b"\t", 1)
                if info.startswith(b"100"):
                    self.files[path.decode()] = info.split()[-1].decode()

    def read(self, name):
        path = (self.root / name).resolve()
        if name not in self.files or not path.is_relative_to(self.root):
            raise ValueError(name)
        raw = path.read_bytes()
        if hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest() != self.files[name]:
            raise ValueError("Modified: " + name)
        return raw.decode("utf-8-sig")

    def load(self, name):
        return json.loads(self.read(name))


def prompts(node):
    if isinstance(node, list):
        for item in node:
            yield from prompts(item)
    elif isinstance(node, dict):
        if isinstance(node.get("question"), str) and "options" in node:
            yield node["question"]
        for item in node.values():
            yield from prompts(item)


def counts(texts):
    freq = Counter(normalize(t).casefold() for t in texts if normalize(t))
    return dict(total=freq.total(), distinct=len(freq),
                distinct_words_sum=sum(len(t.split()) for t in freq))


def quiz_refs(hg):
    quiz = hg.load("data/quiz/manifest.json")
    refs = quiz["files"] + [r["file"] for key in ("sets","subjectPackages","targets")
                            for r in quiz[key]]
    for key in ("historie","religion","politikk"):
        refs.extend("data/quiz/" + f for f in quiz[key].values())
    return refs


def catalog(hg, aha):
    people = set(hg.load("data/people/manifest.json")["files"])
    cards = []
    for f in sorted(people):
        doc = hg.load("data/" + f)
        cards.extend(doc if isinstance(doc, list) else [doc])
    paragraphs = counts(p for card in cards for k in ("desc", "popupDesc")
                        for p in pieces(card.get(k)))
    refs = quiz_refs(hg)
    files = sorted(set(refs))
    questions = counts(q for f in files for q in prompts(hg.load(f)))
    paths = set(hg.load("data/leksikon/sprak/manifest.json")["place_files"].values())
    entries = [e for f in paths for e in hg.load(f)["entries"]]
    library = aha.load("knowledge/sprakbibliotek/intake.nb.json")["entries"]
    courses = {}
    for f in sorted(aha.files):
        if f.startswith("akademi/skrivekunst/") and f.endswith(".md"):
            parts = f.split("/")
            if len(parts) < 4 or parts[2] == "kildebevaring":
                continue
            group = courses.setdefault(parts[2], dict(files=0, raw_tokens_whitespace=0))
            group["files"] += 1
            group["raw_tokens_whitespace"] += len(aha.read(f).split())
    return dict(training=False, history_go=hg.rev, aha_echonet=aha.rev,
                people=dict(files=len(people), records=len(cards),
                            ids=len({c["id"] for c in cards}), paragraphs=paragraphs),
                quiz=dict(references=len(refs), files=len(files), questions=questions),
                local_language=dict(files=len(paths), entries=len(entries)),
                language_library=dict(records=len(library), status=Counter(e["status"] for e in library),
                                      headwords=counts(e["headword"] for e in library)),
                writing_academy=courses)


if __name__ == "__main__":
    print(json.dumps(catalog(Snapshot(sys.argv[1]), Snapshot(sys.argv[2])),
                     indent=2, sort_keys=True, ensure_ascii=False))

"""Summarize paragraph inventory without exporting text or authorizing training."""
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import json,sys,re,unicodedata
from inventory import inventory


def audit(root,revision):
    if not re.fullmatch("[0-9a-f]{40}",revision):
        raise ValueError("Expected a pinned commit")
    root=Path(root)
    inv=inventory(root,False)
    subjects={}
    seen=defaultdict(set)
    counts=Counter()
    flags=Counter()
    for name,subject in inv["subjects"].items():
        files=subject["files"]
        summary=dict(chapters=subject["count"],files=len(files))
        summary.update({key:sum(f[key] for f in files) for key in ("paragraphs","words","linked")})
        subjects[name]=summary
        for f in files:
            doc=json.loads((root/f["file"]).read_text(encoding="utf8"))
            for section in doc["sections"]:
                for t in section["paragraphs"]:
                    norm=" ".join(unicodedata.normalize("NFC",t).split())
                    digest=sha256(norm.encode()).hexdigest()
                    seen[digest].add(f["chapter"])
                    counts[digest]+=1
                    if counts[digest]==1:
                        if re.search('[«»“”"]',norm):
                            flags["quotation_marks"]+=1
                        if re.search(r'https?://|\S+@\S+',norm):
                            flags["url_or_email"]+=1
                        if len(norm.split())<12:
                            flags["under_12_words"]+=1
    assert len(seen)==inv["paragraphs"]
    assert sum(counts.values())==len(seen)+inv["duplicates"]
    assert sum(s["words"] for s in subjects.values())==inv["words"]
    return dict(source=inv["source"],revision=revision,training=False,subjects=subjects,
                totals={k:sum(s[k] for s in subjects.values()) for k in next(iter(subjects.values()))},
                duplicates=inv["duplicates"],repeated_texts=sum(n>1 for n in counts.values()),
                cross_chapter_texts=sum(len(s)>1 for s in seen.values()),review_signals=dict(flags),
                digest=sha256("".join(sorted(seen)).encode()).hexdigest())


if __name__=="__main__":
    print(json.dumps(audit(*sys.argv[1:]),ensure_ascii=False,indent=2))

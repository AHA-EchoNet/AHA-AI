"""Expand the writing curriculum, preserving the previously examined holdout."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from academy_writing_curriculum import validate, FIXTURE
from academy_writing_expansion import combine, EXPANSION, git_blob
from academy_writing_intake import fingerprint

NEW = Path(__file__).parent / "examples" / "academy-writing-curriculum-3.4.json"
EXPANSION_BLOB = "d68516c3276eea77dd72236862e0366b5ed969a9"


def assemble(base_raw, expansion_raw, new_raw):
    if git_blob(expansion_raw) != EXPANSION_BLOB:
        raise ValueError("3.1 curriculum changed")
    previous = combine(base_raw, expansion_raw)
    new = validate(json.loads(new_raw.decode("utf-8")), train_per_category=4)
    all_rows = previous["train"] + previous["holdout"] + new
    for key in ("id", "group"):
        if len({r[key] for r in all_rows}) != len(all_rows):
            raise ValueError("Cross-version identity collision")
    texts = [fingerprint(" ".join(r[k].casefold().split()))
             for r in all_rows for k in ("brief", "before", "after")]
    if len(set(texts)) != len(texts):
        raise ValueError("Cross-version exact text collision")
    # Previously inspected holdout remains separate, never a training source.
    return {"train": previous["train"] + [r for r in new if r["split"]=="train"],
            "examined_holdout": previous["holdout"],
            "fresh_development": [r for r in new if r["split"]=="holdout"]}


def report(base_raw, expansion_raw, new_raw):
    parts = assemble(base_raw, expansion_raw, new_raw)
    return dict(format="aha-writing-curriculum-3.4-report",
                counts={s:len(rows) for s,rows in parts.items()},
                by_category={s:dict(Counter(r["category"] for r in rows))
                             for s,rows in parts.items()},
                part_sha256={s:fingerprint(rows) for s,rows in parts.items()},
                source_sha256=[hashlib.sha256(raw).hexdigest()
                               for raw in (base_raw, expansion_raw, new_raw)],
                training_approved=0, training_started=False,
                independent_evaluation=False, production_ready=False)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--allow-demo",action="store_true",required=True)
    p.parse_args()
    print(json.dumps(report(FIXTURE.read_bytes(),EXPANSION.read_bytes(),NEW.read_bytes()),
                     ensure_ascii=False,sort_keys=True))

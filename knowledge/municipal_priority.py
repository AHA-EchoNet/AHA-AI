"""Municipal pilot priority: local review only, no permission decisions.

The existing pilot inventory is immutable. Public probe prints counts only.
Screening is heuristic and never certifies privacy or OCR quality.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

from knowledge import split_for
from literature_intake import write_private
from pilot_decisions import prepare
from pilot_quality_audit import audit, normalized_words
from pilot_triage import collect, sha
from sakspapir_probe import inspect
from samtale_probe import review_flags

GOALS = {"train": 40, "validation": 8}
GROUP_CAP = 4
MIN_WORDS = 12

# Broad review signals only: no inference about an identified person.
CASE_SIGNAL = re.compile(
    r"\b(?:fødselsnummer|personnummer|pasientjournal|barnevernssak|"
    r"individuell\s+opplæringsplan|taushetsbelagt|unntatt\s+offentlighet|"
    r"helseopplysninger|personopplysninger|saksbehandlerens\s+telefon)\b", re.I)
BROKEN = re.compile(r"\ufffd|(?:\|\s*){4,}|(?:_\s*){4,}|\b\w{40,}\b")


def warnings(text):
    reasons = set(review_flags(text))
    if CASE_SIGNAL.search(text):
        reasons.add("sensitive_case_signal")
    if BROKEN.search(text):
        reasons.add("possible_ocr_damage")
    if len(normalized_words(text)) < MIN_WORDS:
        reasons.add("too_few_words")
    return sorted(reasons)


def prioritize(items):
    items = list(items)
    if len({r["sha256"] for r in items}) != len(items):
        raise ValueError("Ambiguous pilot identity")
    risks = {r["sha256"]: r for r in audit(items)}
    bins = defaultdict(lambda: defaultdict(list))
    screened = Counter()
    for row in items:
        if row["source"] != "municipal":
            continue
        if row["split"] not in GOALS or row["split"] != split_for(row["group"]):
            raise ValueError("Unexpected municipal split")
        reasons = warnings(row["text"])
        if row["language_hint"] != "nb":
            reasons.append("bokmal_unconfirmed")
        if risks[row["sha256"]]["level"] != "green":
            reasons.append("quality_audit_warning")
        if reasons:
            screened.update(set(reasons))
            continue
        bins[row["split"]][row["group"]].append(row)
    chosen = []
    for split, target in GOALS.items():
        pools = bins[split]
        for group in pools:
            pools[group].sort(key=lambda r: r["sha256"])
        count = 0
        for i in range(GROUP_CAP):
            for group in sorted(pools):
                if count >= target:
                    break
                if i < len(pools[group]):
                    chosen.append(pools[group][i])
                    count += 1
    ids = {r["sha256"] for r in chosen}
    return chosen, chosen + [r for r in items if r["sha256"] not in ids], screened


def standalone(folder):
    """Bounded sample from pinned public corpus, not exportable inventory."""
    pools = Counter()
    seen = set()
    items = []
    screened = Counter()

    def observe(document, ordinal, lang, text):
        group = "municipal:" + sha(document)
        split = split_for(group)
        if split not in GOALS or lang != "nb" or not 90 <= len(text) <= 600:
            return
        reasons = warnings(text)
        if reasons:
            screened.update(reasons)
            return
        key = " ".join(normalized_words(text))
        if key in seen or pools[group] >= GROUP_CAP:
            return
        if len(items) >= 100000:
            raise ValueError("Candidate bound exceeded")
        seen.add(key)
        pools[group] += 1
        items.append(dict(source="municipal", group=group, split=split,
                          locator=[document, ordinal], language_hint=lang,
                          text=text, sha256=sha(text), flags=[]))

    archive = inspect(folder / "municipal", page_observer=observe)
    return items, screened, archive


def summary(items, chosen, screened, mode):
    return dict(mode=mode, municipal_candidates=sum(r["source"] == "municipal" for r in items),
                priority_records={s: sum(r["split"] == s for r in chosen) for s in GOALS},
                priority_groups={s: len({r["group"] for r in chosen if r["split"] == s}) for s in GOALS},
                priority_words=sum(len(normalized_words(r["text"])) for r in chosen),
                warning_counts=dict(sorted(screened.items())), targets=GOALS,
                training_approved=0, training_started=False, source_text_exported=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--public-aggregate-probe", action="store_true")
    mode.add_argument("--private-review", type=Path)
    a = p.parse_args()
    try:
        if a.public_aggregate_probe:
            items, earlier, archive = standalone(a.folder)
            chosen, _, screened = prioritize(items)
            result = summary(items, chosen, earlier + screened, "standalone_municipal_estimate")
            result["archive_counts"] = archive["counts"]
            result["archive_words"] = archive["unique_page_words"]
        else:
            selected, flagged, _ = collect(a.folder)
            items = flagged + selected
            chosen, ordered, screened = prioritize(items)
            write_private(a.private_review, json.dumps(prepare(ordered), ensure_ascii=False, indent=2) + "\n")
            result = summary(items, chosen, screened, "complete_private_pilot_review")
        print("AHA_MUNICIPAL_PRIORITY " + json.dumps(result, sort_keys=True))
    except Exception as exc:
        print("Municipal priority failed: " + type(exc).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

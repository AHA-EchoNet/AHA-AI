"""Prioritize existing literary pilot candidates without changing their identity.

The public probe uses only the pinned literature archive and emits aggregates.
The local command reorders the complete mixed-source pilot review queue; it
never changes the inventory, grants permissions, exports, or trains.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from knowledge import split_for
from literature_crosswalk import match
from literature_intake import archive_bytes, write_private
from pilot_decisions import prepare
from pilot_triage import literature, collect, sha
from pilot_quality_audit import audit, normalized_words
from samtale_probe import review_flags

GOALS = {"train": 40, "validation": 8}
GROUP_CAP = 8


def eligible_paths(report):
    return {r["archive_path"] for r in report["works"]
            if r.get("alternative_title_candidate") and r.get("author_exact")
            and not r.get("grouped") and r.get("parser_passages", 0)
            and r.get("archive_path")}


def prioritize(items, paths):
    """Return ordered identities from existing inventory, not new approvals."""
    items = list(items)
    if len({r["sha256"] for r in items}) != len(items):
        raise ValueError("Ambiguous candidate identity")
    quality = {r["sha256"]: r for r in audit(items)}
    pools = defaultdict(lambda: defaultdict(list))
    for row in items:
        if row["source"] != "literature" or row["locator"][0] not in paths:
            continue
        if row["split"] not in GOALS or row["split"] != split_for(row["group"]):
            raise ValueError("Unexpected split")
        if quality[row["sha256"]]["level"] == "red":
            continue
        pools[row["split"]][row["group"]].append(row)
    chosen = []
    for split, goal in GOALS.items():
        groups = pools[split]
        for rows in groups.values():
            rows.sort(key=lambda r: (quality[r["sha256"]]["level"] != "green",
                                     r["sha256"]))
        for i in range(GROUP_CAP):
            for group in sorted(groups):
                if len([r for r in chosen if r["split"] == split]) >= goal:
                    break
                if i < len(groups[group]):
                    chosen.append(groups[group][i])
    ids = {r["sha256"] for r in chosen}
    ordered = chosen + [r for r in items if r["sha256"] not in ids]
    return chosen, ordered


def literary_probe(folder, paths):
    """Standalone candidate estimate; NOT the mixed-source export inventory."""
    seen = set()
    pools = Counter()
    items = []
    for group, locator, lang, text in literature(folder):
        if locator[0] not in paths:
            continue
        if review_flags(text):
            continue
        key = " ".join(normalized_words(text))
        if not key or key in seen or pools[group] >= 12:
            continue
        seen.add(key)
        pools[group] += 1
        items.append(dict(source="literature", group=group, split=split_for(group),
                          locator=locator, language_hint=lang, text=text,
                          sha256=sha(text), flags=[]))
    return items


def summary(items, chosen, paths, mode):
    return dict(mode=mode, matched_work_paths=len(paths),
                input_candidates=len(items),
                priority_records={s: sum(r["split"] == s for r in chosen) for s in GOALS},
                priority_groups={s: len({r["group"] for r in chosen if r["split"] == s}) for s in GOALS},
                priority_words=sum(len(normalized_words(r["text"])) for r in chosen),
                priority_language_hints=dict(Counter(r["language_hint"] for r in chosen)),
                targets=dict(GOALS), training_approved=0, training_started=False,
                source_text_exported=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--catalogue", type=Path, default=Path(__file__).with_name(
        "literature-publisher-crosswalk-5.1.json"))
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--public-literature-probe", action="store_true")
    mode.add_argument("--private-review", type=Path)
    a = p.parse_args()
    try:
        paths = eligible_paths(match(archive_bytes(a.folder / "literature"),
                    json.loads(a.catalogue.read_text(encoding="utf-8"))))
        if a.public_literature_probe:
            items = literary_probe(a.folder, paths)
            chosen, _ = prioritize(items, paths)
            result = summary(items, chosen, paths, "standalone_literature_estimate")
        else:
            selected, flagged, _ = collect(a.folder)
            items = flagged + selected
            chosen, ordered = prioritize(items, paths)
            write_private(a.private_review, json.dumps(prepare(ordered),
                          ensure_ascii=False, indent=2) + "\n")
            result = summary(items, chosen, paths, "complete_private_pilot_review")
            result["private_review_written"] = True
        print("AHA_LITERATURE_PRIORITY " + json.dumps(result, sort_keys=True))
    except Exception as exc:
        print("Literary priority failed: " + type(exc).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

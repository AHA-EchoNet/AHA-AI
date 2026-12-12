"""Unified private review queue; no changes to inventory or permissions."""
import argparse
import json
from pathlib import Path
import sys

from literature_crosswalk import match
from literature_intake import archive_bytes, write_private
from literature_priority import eligible_paths, prioritize as literary, summary as literary_summary
from municipal_priority import prioritize as municipal, summary as municipal_summary
from pilot_decisions import prepare, reconcile
from speech_priority import prioritize as speech, load_metadata
from pilot_rights_registry import load_pilot, archive_revisions


def build(items, paths, speech_metadata):
    items = list(items)
    lit, _ = literary(items, paths, validation_reserve=True)
    mun, _, warnings = municipal(items)
    spoken, _, spoken_report = speech(items, speech_metadata)
    priority = lit + mun + spoken
    keys = {r["sha256"] for r in priority}
    if len(keys) != len(priority):
        raise ValueError("Overlapping source priorities")
    ordered = priority + [r for r in items if r["sha256"] not in keys]
    reviewed = prepare(ordered)
    reconcile(items, reviewed)
    return reviewed, dict(
        mode="complete_private_pilot_review", total=len(items),
        prioritized=len(priority),
        literature=literary_summary(items, lit, paths, "mixed_inventory"),
        municipal=municipal_summary(items, mun, warnings, "mixed_inventory"),
        speech=spoken_report,
        training_approved=0, training_started=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--catalogue", type=Path, default=Path(__file__).with_name(
        "literature-publisher-crosswalk-5.1.json"))
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--private-review", type=Path)
    mode.add_argument("--public-aggregate-probe", action="store_true")
    a = p.parse_args()
    try:
        items, revisions = load_pilot(a.folder)
        paths = eligible_paths(match(archive_bytes(a.folder / "literature"),
                        json.loads(a.catalogue.read_text(encoding="utf-8"))))
        reviewed, report = build(items, paths, load_metadata(a.folder / "speech"))
        if archive_revisions(a.folder) != revisions:
            raise ValueError("Archives changed during review preparation")
        if a.private_review:
            write_private(a.private_review, json.dumps(reviewed, ensure_ascii=False, indent=2) + "\n")
        else:
            report["mode"] = "combined_public_aggregate_probe"
        report["private_review_written"] = bool(a.private_review)
        print("AHA_UNIFIED_PRIORITY " + json.dumps(report, sort_keys=True))
    except Exception as exc:
        print("Unified review failed: " + type(exc).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

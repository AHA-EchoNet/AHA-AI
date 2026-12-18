"""Speech review priorities, with exact metadata and speaker split checks.

No identity, transcription, or recording details are written to public logs.
A metadata speaker ID is not proof of real-world speaker identity or consent.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
import zipfile

from knowledge import split_for
from literature_intake import digest
from pilot_quality_audit import audit, normalized_words
from pilot_triage import sha, select
from samtale_probe import pilot_candidates, extend_review, review_flags

GOALS = {"train": 20, "validation": 4}
SPEAKER_CAP = 4
RECORDING_CAP = 4
METADATA_SHA = "30ebe13b4183f89ddec9e10707daa84f4d9a2344dc605fcc5f6c8327436e5e2b"


def index_metadata(rows):
    result = {}
    for row in rows:
        for field in ("file_name", "speaker_id", "source_file_id"):
            if not isinstance(row[field], str) or not row[field].strip():
                raise ValueError("Invalid speech metadata identifier")
        if row["file_name"] in result or not isinstance(row["transcription"], str):
            raise ValueError("Invalid or duplicate speech metadata")
        result[row["file_name"]] = row
    return result


def load_metadata(path):
    with zipfile.ZipFile(path) as archive:
        files = [m for m in archive.infolist() if Path(m.filename).name == "metadata.jsonl"]
        if len(files) != 1 or not 0 < files[0].file_size <= 64_000_000:
            raise ValueError("Unexpected speech metadata inventory")
        data = archive.read(files[0])
    if digest(data) != METADATA_SHA:
        raise ValueError("Speech metadata revision mismatch")
    return index_metadata(json.loads(line) for line in data.splitlines() if line.strip())


def prioritize(items, metadata):
    """Check every speech item in the inventory, including flagged items."""
    items = list(items)
    if len({r["sha256"] for r in items}) != len(items):
        raise ValueError("Ambiguous review inventory")
    quality = {r["sha256"]: r for r in audit(items)}
    owners = defaultdict(set)
    recording_owners = defaultdict(set)
    linked = []
    for item in items:
        if item["source"] != "speech":
            continue
        row = metadata.get(item["locator"])
        if row is None:
            raise ValueError("Speech locator missing from pinned metadata")
        group = "nb-samtale:" + row["source_file_id"]
        if (item["group"] != group or item["split"] not in GOALS
                or split_for(group) != item["split"]
                or item["text"] != row["transcription"]
                or item["sha256"] != sha(row["transcription"])
                or row["orthography"] not in ("bm", "nb", "bokmål")):
            raise ValueError("Speech provenance mismatch")
        owners[row["speaker_id"]].add(item["split"])
        recording_owners[group].add(item["split"])
        linked.append((item, row["speaker_id"]))
    if any(len(splits) != 1 for splits in owners.values()) or any(
            len(splits) != 1 for splits in recording_owners.values()):
        raise ValueError("Speaker or recording crosses pilot split")
    bins = defaultdict(lambda: defaultdict(list))
    warnings = Counter()
    for item, speaker in linked:
        reasons = set(review_flags(item["text"]))
        if quality[item["sha256"]]["level"] != "green":
            reasons.add("quality_audit_warning")
        if len(normalized_words(item["text"])) < 12:
            reasons.add("too_few_words")
        if reasons:
            warnings.update(reasons)
        else:
            bins[item["split"]][speaker].append(item)
    chosen = []
    chosen_speakers = defaultdict(set)
    for split, target in GOALS.items():
        counts = Counter()
        speaker_counts = Counter()
        queues = bins[split]
        for queue in queues.values():
            queue.sort(key=lambda r: r["sha256"])
        # One passage per speaker per round, also limiting recording concentration.
        while sum(speaker_counts.values()) < target:
            changed = False
            for speaker in sorted(queues):
                if speaker_counts[speaker] >= SPEAKER_CAP:
                    continue
                queue = queues[speaker]
                while queue and counts[queue[0]["group"]] >= RECORDING_CAP:
                    queue.pop(0)
                if not queue:
                    continue
                item = queue.pop(0)
                chosen.append(item)
                chosen_speakers[split].add(speaker)
                speaker_counts[speaker] += 1
                counts[item["group"]] += 1
                changed = True
                if sum(speaker_counts.values()) >= target:
                    break
            if not changed:
                break
    keys = {r["sha256"] for r in chosen}
    report = dict(input_speech=len(linked), metadata_speaker_groups=len(owners),
                  metadata_recording_groups=len(recording_owners),
                  cross_split_metadata_speakers=0, cross_split_recordings=0,
                  priority_records={s: sum(r["split"] == s for r in chosen) for s in GOALS},
                  priority_speakers={s: len(chosen_speakers[s]) for s in GOALS},
                  priority_recordings={s: len({r["group"] for r in chosen if r["split"] == s}) for s in GOALS},
                  priority_words=sum(len(normalized_words(r["text"])) for r in chosen),
                  warning_counts=dict(sorted(warnings.items())), targets=GOALS,
                  training_approved=0, training_started=False, source_text_exported=False,
                  consent_verified=False, real_identity_verified=False)
    return chosen, chosen + [r for r in items if r["sha256"] not in keys], report


def standalone(metadata):
    """Recreate speech portion of existing triage; no other sources loaded."""
    rows = list(metadata.values())
    groups, _ = extend_review(rows, pilot_candidates(rows))
    seen = set()
    pools = defaultdict(lambda: defaultdict(list))
    flagged = []
    for group in groups:
        for member in group["segments"]:
            name = member["file_name"]
            text = metadata[name]["transcription"]
            key = sha(" ".join(__import__("re").findall(r"\w+", text.casefold())))
            if key in seen:
                continue
            seen.add(key)
            issues = review_flags(text)
            item = dict(source="speech", group=group["group_id"], split=group["split"],
                        locator=name, language_hint="nb", text=text, sha256=sha(text), flags=issues)
            if issues:
                flagged.append(item)
            else:
                pools[item["source"], item["split"]][item["group"]].append(item)
    return flagged + select(pools)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--public-aggregate-probe", action="store_true", required=True)
    a = p.parse_args()
    try:
        metadata = load_metadata(a.archive)
        _, _, report = prioritize(standalone(metadata), metadata)
        report["mode"] = "standalone_speech_estimate"
        report["archive_metadata_segments"] = len(metadata)
        report["archive_metadata_speakers"] = len({r["speaker_id"] for r in metadata.values()})
        print("AHA_SPEECH_PRIORITY " + json.dumps(report, sort_keys=True))
    except Exception as exc:
        print("Speech priority failed: " + type(exc).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

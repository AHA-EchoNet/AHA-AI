"""Private, per-item triage of pinned archives. CI emits only totals."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

from knowledge import split_for
from literature_archive_probe import metadata, PINNED_SHA256
from literature_intake import archive_bytes, digest, passages, review_queue, xml_members, write_private
from samtale_probe import extend_review, pilot_candidates, review_flags
from sakspapir_probe import inspect


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def speech(folder):
    with zipfile.ZipFile(folder / "speech") as archive:
        files = [m for m in archive.infolist() if Path(m.filename).name == "metadata.jsonl"]
        if len(files) != 1 or files[0].file_size > 64_000_000:
            raise ValueError("Metadata inventory")
        data = archive.read(files[0])
    if digest(data) != "30ebe13b4183f89ddec9e10707daa84f4d9a2344dc605fcc5f6c8327436e5e2b":
        raise ValueError("Metadata digest")
    rows = [json.loads(line) for line in data.splitlines() if line.strip()]
    by_name = {r["file_name"]: r for r in rows}
    groups, _ = extend_review(rows, pilot_candidates(rows))
    for group in groups:
        for item in group["segments"]:
            filename = item["file_name"]
            yield group["group_id"], filename, "nb", by_name[filename]["transcription"]


def literature(folder, *, held_out=False):
    raw = archive_bytes(folder / "literature")
    if digest(raw) != PINNED_SHA256:
        raise ValueError("Literature digest")
    eligible = {w["path"] for w in review_queue(raw)["works"]}
    for path, data in xml_members(raw):
        if path not in eligible:
            continue
        authors, language, _, _, status, names = metadata(data)
        labels = names or authors
        if status == "conflict" or len(labels) != 1:
            continue
        group = "literature:" + sha(next(iter(labels)))
        if (split_for(group) == "test") != held_out:
            continue
        for row in passages(data)[0]:
            if "work_index" not in row and 90 <= len(row["text"]) <= 600:
                yield group, [path, row["index"]], language, row["text"]


def collect(folder):
    pools = defaultdict(lambda: defaultdict(list))
    flagged = []
    seen = set()
    flags = Counter()

    def offer(source, group, locator, language, text):
        split = split_for(group)
        if split == "test":
            return
        issues = review_flags(text)
        if source == "speech" and issues:
            flags.update(issues)
        elif issues:
            return
        bucket = pools[source, split][group]
        if source != "speech" and len(bucket) >= 12:
            return
        key = sha(" ".join(re.findall(r"\w+", text.casefold())))
        if key in seen:
            return
        seen.add(key)
        item = dict(source=source, group=group, split=split, locator=locator,
                    language_hint=language, text=text, sha256=sha(text), flags=issues)
        if issues:
            flagged.append(item)
        else:
            bucket.append(item)

    for group, locator, lang, text in speech(folder):
        offer("speech", group, locator, lang, text)
    for group, locator, lang, text in literature(folder):
        offer("literature", group, locator, lang, text)

    def page(document, ordinal, lang, text):
        if lang == "nb" and 90 <= len(text) <= 600:
            offer("municipal", "municipal:" + sha(document), [document, ordinal], lang, text)

    inspect(folder / "municipal", page_observer=page)
    return select(pools), flagged, dict(flags)


def select(pools):
    selected = []
    for source in ("speech", "literature", "municipal"):
        for split, goal in (("train", 100), ("validation", 21)):
            groups = pools[source, split]
            ordered = [groups[g] for g in sorted(groups)]
            count = 0
            for index in range(max(map(len, ordered), default=0)):
                for rows in ordered:
                    if index < len(rows):
                        selected.append(rows[index])
                        count += 1
                        if count == goal:
                            break
                if count == goal:
                    break
    return selected


def report(selected, flagged, flags):
    totals = {}
    for source in ("speech", "literature", "municipal"):
        rows = [r for r in selected if r["source"] == source]
        totals[source] = dict(records=dict(Counter(r["split"] for r in rows)),
                              groups=len({r["group"] for r in rows}),
                              words=sum(len(re.findall(r"\w+", r["text"])) for r in rows),
                              nb_hint=sum(r["language_hint"] == "nb" for r in rows))
    return dict(sources=totals, unique_flagged=len(flagged), flags=flags,
                training_approved=0, training_started=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--private-review", type=Path)
    args = parser.parse_args()
    selected, flagged, flags = collect(args.folder)
    if args.private_review:
        from pilot_decisions import prepare
        write_private(args.private_review, json.dumps(prepare(flagged + selected), ensure_ascii=False, indent=2))
    print("AHA_TRIAGE " + json.dumps(report(selected, flagged, flags)))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit("Triage failed: " + type(exc).__name__)

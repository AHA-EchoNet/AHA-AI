"""Advisory pilot quality audit; never changes review or training approval."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata

from knowledge import split_for
from literature_intake import write_private
from samtale_probe import review_flags

VERSION = "4.2"
SOURCES = ("speech", "literature", "municipal")
LEVELS = ("green", "yellow", "red")
HARD = {"invalid_source", "invalid_split", "invalid_digest", "invalid_flags",
        "empty_text", "cross_split_duplicate", "group_split_conflict",
        "possible_contact_or_identifier", "possible_personal_detail"}
KNOWN_FLAGS = {"possible_contact_or_identifier", "possible_personal_detail",
               "open_ending", "repetition"}


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalized_words(text):
    return re.findall(r"\w+", unicodedata.normalize("NFKC", text).casefold())


def audit(items):
    entries = []
    by_key = defaultdict(list)
    by_group = defaultdict(list)
    for item in items:
        text = item.get("text")
        if not isinstance(text, str):
            text = ""
        source = item.get("source")
        source = source if source in SOURCES else "unknown"
        group, split = item.get("group"), item.get("split")
        valid_group = isinstance(group, str) and bool(group.strip())
        valid_split = split in ("train", "validation")
        split = split if valid_split else "unknown"
        reasons = set()
        if source == "unknown":
            reasons.add("invalid_source")
        if not valid_group or not valid_split or split_for(group) != split:
            reasons.add("invalid_split")
        if valid_group:
            by_group[group].append((len(entries), split))
        expected = digest(text)
        if item.get("sha256") != expected:
            reasons.add("invalid_digest")
        flags = item.get("flags")
        if not isinstance(flags, list) or any(not isinstance(f, str) for f in flags):
            reasons.add("invalid_flags")
            flags = []
        for flag in flags:
            reasons.add(flag if flag in KNOWN_FLAGS else "unknown_flag")
        # Recompute flags instead of trusting supplied evidence.
        reasons.update(review_flags(text))
        if "\ufffd" in text or any(unicodedata.category(c) in ("Cc", "Cf")
                                   and c not in "\n\r\t" for c in text):
            reasons.add("possible_encoding_damage")
        if re.search(r"</?(?:div|span|br|p|page|body|head|note|lb|pb)\b[^>]*>|&(?:amp|nbsp|lt|gt);", text, re.I):
            reasons.add("possible_markup")
        words = normalized_words(text)
        if not words:
            reasons.add("empty_text")
        if len(words) >= 8:
            by_key[" ".join(words)].append((len(entries), split))
        if len(words) < 4:
            reasons.add("short_passage")
        if len(text) > 600:
            reasons.add("long_passage")
        if item.get("language_hint") not in ("nb", "nb-NO", "nob"):
            reasons.add("bokmal_unconfirmed")
        entries.append((expected, source, split, reasons))
    for positions in by_key.values():
        if len(positions) > 1:
            cross = len({split for _, split in positions}) > 1
            for index, _ in positions:
                entries[index][3].add("duplicate_passage")
                if cross:
                    entries[index][3].add("cross_split_duplicate")
    for positions in by_group.values():
        if len({split for _, split in positions}) > 1:
            for index, _ in positions:
                entries[index][3].add("group_split_conflict")
    rows = []
    for sha, source, split, reasons in entries:
        level = "red" if reasons & HARD else "yellow" if reasons else "green"
        rows.append(dict(sha256=sha, source=source, split=split, level=level,
                         reasons=sorted(reasons), training_approved=False))
    return rows


def report(rows):
    counts = Counter(r["level"] for r in rows)
    by_source = Counter((r["source"], r["level"]) for r in rows)
    return dict(version=VERSION, total=len(rows),
                levels={level: counts[level] for level in LEVELS},
                sources={s: {level: by_source[s, level] for level in LEVELS}
                         for s in (*SOURCES, "unknown")},
                reasons=dict(sorted(Counter(reason for row in rows
                                            for reason in row["reasons"]).items())),
                training_approved=0, training_started=False,
                rights_verified=False, privacy_verified=False)


def audit_bundle(items):
    """Combine independent risk classification and descriptive language signals."""
    from pilot_language_profile import profile, summarize
    items = list(items)
    rows = audit(items)
    profiles = [profile(item.get("text"), row["source"], item.get("language_hint"))
                for item, row in zip(items, rows)]
    from pilot_content_profile import content_profile, summarize_content
    content = [content_profile(item.get("text"), row["source"])
               for item, row in zip(items, rows)]
    summary = report(rows)
    summary["language_profile"] = summarize(profiles)
    summary["content_profile"] = summarize_content(content)
    return {"summary": summary,
            "rows": [dict(row, language_profile=p, content_profile=c)
                     for row, p, c in zip(rows, profiles, content)]}


def main():
    from pilot_triage import collect
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--private-report", type=Path)
    args = parser.parse_args()
    selected, flagged, _ = collect(args.folder)
    bundle = audit_bundle(flagged + selected)
    summary = bundle["summary"]
    if args.private_report:
        write_private(args.private_report, json.dumps(
            bundle, ensure_ascii=False, indent=2) + "\n")
    print("AHA_QUALITY " + json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit("Quality audit failed: " + type(exc).__name__)

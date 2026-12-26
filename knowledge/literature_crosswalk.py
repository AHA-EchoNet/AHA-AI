"""Read-only crosswalk of publisher hints to the pinned public literature archive.

Exact basename and conservative metadata checks are not rights clearance.
Public stdout contains aggregate counts only; detailed metadata stays local.
"""
import argparse
from collections import Counter, defaultdict
import json
import re
from pathlib import Path, PurePosixPath
import sys
import unicodedata
import xml.etree.ElementTree as ET

from literature_intake import (archive_bytes, digest, xml_members, parse_document,
    passages, EXTERNAL_DTD, DECLARATION, TEI, write_private, LiteratureSchemaError)
from literature_archive_probe import PINNED_SHA256, metadata

FLAGS = ("training_approved", "redistribution_approved", "public_content")
FORMAT = "aha-literature-publisher-crosswalk-5.1"


def key(value):
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def validate_catalogue(catalogue):
    if (catalogue.get("format") != FORMAT or catalogue.get("mode") != "metadata_only"
            or catalogue.get("archive_sha256") != PINNED_SHA256):
        raise ValueError("Unexpected catalogue")
    works = catalogue["works"]
    identities = set()
    hints = set()
    for work in works:
        ident = (work["author_id"], key(work["title"]))
        if ident in identities or not all(work.get(f) is False for f in FLAGS):
            raise ValueError("Duplicate identity or unexpected approval")
        identities.add(ident)
        if work.get("archive_path") is not None or work.get("xml_sha256") is not None:
            raise ValueError("Catalogue contains pre-bound member")
        hint = work["publisher_xml_basename_hint"]
        if hint is not None:
            if (not isinstance(hint, str) or PurePosixPath(hint).name != hint
                    or "\\" in hint or not hint.lower().endswith(".xml")
                    or hint.casefold() in hints):
                raise ValueError("Invalid or duplicate hint")
            hints.add(hint.casefold())
    return works


def title_words(value):
    # Ignore punctuation only; never translate spelling or strip arbitrary words.
    return tuple(re.findall(r"\w+", key(value)))


def title_signals(root, ns, expected):
    """Alternative metadata hints, not an edition or work identity decision."""
    fields = {
        "header": f"./{ns}teiHeader/{ns}fileDesc/{ns}titleStmt/{ns}title",
        "bibliography": f"./{ns}teiHeader/{ns}fileDesc/{ns}sourceDesc//{ns}title",
        "front_title": f"./{ns}text/{ns}front//{ns}docTitle",
        "front_title_part": f"./{ns}text/{ns}front//{ns}titlePart",
    }
    target = title_words(expected)
    present = []
    exact = []
    for label, path in fields.items():
        values = [title_words(" ".join(node.itertext())) for node in root.findall(path)]
        if any(values):
            present.append(label)
        if target and target in values:
            exact.append(label)
    return dict(title_fields_present=present, title_fields_match=exact,
                alternative_title_candidate=bool(exact))


def inspect_member(data, work):
    parse_document(data)  # enforce the existing safe parser before metadata access
    xml = EXTERNAL_DTD.sub("", data.decode("utf-8-sig"), count=1)
    if DECLARATION.search(xml):
        raise ValueError("Unexpected declaration")
    root = ET.fromstring(xml)
    ns = TEI if root.tag == TEI + "TEI" else ""
    titles = {key(" ".join(node.itertext())) for node in root.findall(
        f"./{ns}teiHeader/{ns}fileDesc/{ns}titleStmt/{ns}title")}
    titles.discard("")
    authors, language, rights, _, author_status, front = metadata(data)
    labels = authors | front
    rows, _ = passages(data)
    grouped = any("work_index" in row for row in rows)
    return dict(**title_signals(root, ns, work["title"]),
                title_exact=key(work["title"]) in titles,
                author_exact=labels == {key(work["author"])},
                author_metadata=author_status, language_hint=language,
                rights_metadata=rights, grouped=grouped,
                edition_verified=False,
                parser_passages=len(rows),
                pilot_length_candidates=sum(
                    90 <= len(row["text"]) <= 600 and "work_index" not in row for row in rows))


def match(raw, catalogue, *, expected_sha=PINNED_SHA256):
    works = validate_catalogue(catalogue)
    if digest(raw) != expected_sha:
        raise ValueError("Archive digest mismatch")
    wanted = {w["publisher_xml_basename_hint"] for w in works
              if w["publisher_xml_basename_hint"] is not None}
    members = defaultdict(list)
    for path, data in xml_members(raw):
        base = PurePosixPath(path).name
        if base in wanted:
            members[base].append((path, data))
    results = []
    for work in works:
        hint = work["publisher_xml_basename_hint"]
        result = dict(author_id=work["author_id"], title=work["title"],
                      status="no_hint", **dict.fromkeys(FLAGS, False))
        if hint is not None:
            matches = members[hint]
            result["status"] = "missing" if not matches else "ambiguous_basename"
            if len(matches) == 1:
                path, data = matches[0]
                result.update(archive_path=path, xml_sha256=digest(data))
                try:
                    result.update(inspect_member(data, work))
                except (ValueError, ET.ParseError, UnicodeError, RecursionError):
                    result["status"] = "parser_blocked"
                else:
                    result["status"] = ("metadata_match_candidate" if
                        result["title_exact"] and result["author_exact"]
                        and not result["grouped"] and result["parser_passages"]
                        else "metadata_review_required")
        results.append(result)
    return dict(archive_sha256=digest(raw), works=results,
                training_approved=0, training_started=False)


def aggregate(report):
    rows = report["works"]
    return dict(candidates=len(rows), statuses=dict(Counter(r["status"] for r in rows)),
                exact_basename_matches=sum("archive_path" in r for r in rows),
                title_exact=sum(r.get("title_exact", False) for r in rows),
                author_exact=sum(r.get("author_exact", False) for r in rows),
                title_fields_present=dict(Counter(f for r in rows for f in r.get("title_fields_present", []))),
                title_fields_match=dict(Counter(f for r in rows for f in r.get("title_fields_match", []))),
                alternative_title_candidates=sum(r.get("alternative_title_candidate", False) for r in rows),
                alternative_title_and_author_candidates=sum(bool(r.get("alternative_title_candidate") and r.get("author_exact")) for r in rows),
                language_hints=dict(Counter(r["language_hint"] for r in rows if "language_hint" in r)),
                parser_passages=sum(r.get("parser_passages", 0) for r in rows),
                pilot_length_candidates=sum(r.get("pilot_length_candidates", 0) for r in rows),
                edition_verified=0, training_approved=0, training_started=False,
                source_text_exported=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--catalogue", type=Path, default=Path(__file__).with_name(
        "literature-publisher-crosswalk-5.1.json"))
    parser.add_argument("--allow-public-cc0-inspection", action="store_true")
    parser.add_argument("--private-report", type=Path)
    args = parser.parse_args()
    if not args.allow_public_cc0_inspection:
        parser.error("Explicit public inspection opt-in required")
    try:
        report = match(archive_bytes(args.archive), json.loads(args.catalogue.read_text(encoding="utf-8")))
        if args.private_report:
            write_private(args.private_report, json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        print("AHA_LITERATURE_CROSSWALK " + json.dumps(aggregate(report), sort_keys=True))
    except Exception as exc:
        print("Crosswalk failed: " + type(exc).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

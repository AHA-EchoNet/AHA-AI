"""Private, human-attested rights register for the pinned pilot.

A recorded permission is not legal verification. No approval, export, or
training is performed here.
"""
import argparse
from collections import Counter, defaultdict
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

from knowledge import split_for
from literature_intake import write_private
from pilot_quality_audit import digest, SOURCES

VERSION = "4.4"
USES = ("training", "redistribution", "public_content")
STATES = ("pending", "granted", "denied")
DECISION_FIELDS = ("permissions", "basis", "reviewer", "evidence_url",
                   "evidence_sha256", "reviewed_on", "valid_until")


def fingerprint(value):
    return digest(json.dumps(value, sort_keys=True, ensure_ascii=False,
                             separators=(",", ":")))


def is_sha(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def archive_revisions(folder):
    revisions = {}
    for source in SOURCES:
        h = hashlib.sha256()
        with (Path(folder) / source).open("rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        revisions[source] = h.hexdigest()
    return revisions


def scope_for(item):
    source = item["source"]
    locator = item["locator"]
    if source == "speech":
        # Source-file group, not an assertion of common speaker consent.
        if not isinstance(locator, str) or not locator:
            raise ValueError("Invalid speech locator")
        return "recording_group", item["group"]
    if source in ("literature", "municipal"):
        if (not isinstance(locator, list) or len(locator) != 2
                or not isinstance(locator[0], str) or not locator[0]
                or type(locator[1]) is not int or locator[1] < 0):
            raise ValueError("Invalid document locator")
        return ("work" if source == "literature" else "document"), locator[0]
    raise ValueError("Unknown source")


def pending():
    return dict(permissions=dict.fromkeys(USES, "pending"), basis="", reviewer="",
                evidence_url="", evidence_sha256="", reviewed_on="", valid_until="")


def prepare_registry(items, revisions):
    if set(revisions) != set(SOURCES) or not all(is_sha(v) for v in revisions.values()):
        raise ValueError("Exact source archive revisions required")
    items = list(items)
    by_scope = defaultdict(list)
    ids = set()
    locators = set()
    for item in items:
        source = item["source"]
        key = item["sha256"]
        if (source not in SOURCES or not isinstance(item["text"], str)
                or key != digest(item["text"]) or key in ids
                or not isinstance(item["group"], str) or not item["group"]
                or item["split"] not in ("train", "validation")
                or split_for(item["group"]) != item["split"]):
            raise ValueError("Invalid pilot inventory")
        loc = fingerprint([source, item["locator"]])
        if loc in locators:
            raise ValueError("Repeated source locator")
        ids.add(key)
        locators.add(loc)
        kind, name = scope_for(item)
        by_scope[source, kind, name].append(item)
    scopes = []
    for (source, kind, name), rows in sorted(by_scope.items()):
        rev = revisions[source]
        scope_id = fingerprint([source, rev, kind, name])
        members = sorted(r["sha256"] for r in rows)
        scopes.append(dict(scope_id=scope_id, source=source, archive_sha256=rev,
                           scope_kind=kind, scope_locator=name, passage_sha256=members,
                           **pending()))
    return dict(version=VERSION, revisions=dict(revisions),
                inventory_sha256=fingerprint(sorted(items, key=lambda r: r["sha256"])),
                population=len(items), scopes=scopes)


def parse_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("Invalid review date")
    return date.fromisoformat(value)


def validate_decision(row, today):
    permissions = row["permissions"]
    if (not isinstance(permissions, dict) or set(permissions) != set(USES)
            or any(v not in STATES for v in permissions.values())):
        raise ValueError("Invalid permission states")
    if any(not isinstance(row[k], str) for k in DECISION_FIELDS if k != "permissions"):
        raise ValueError("Invalid evidence fields")
    if all(v == "pending" for v in permissions.values()):
        if any(row[k] for k in DECISION_FIELDS if k != "permissions"):
            raise ValueError("Pending scope must not contain a partial attestation")
        return "pending"
    if not row["basis"].strip() or not row["reviewer"].strip() or not is_sha(row["evidence_sha256"]):
        raise ValueError("Documented rights evidence and reviewer required")
    url = urlsplit(row["evidence_url"])
    if url.scheme != "https" or not url.hostname or url.username or url.password:
        raise ValueError("HTTPS evidence reference required")
    checked = parse_date(row["reviewed_on"])
    if checked > today:
        raise ValueError("Future review date")
    if row["valid_until"]:
        expires = parse_date(row["valid_until"])
        if expires < checked:
            raise ValueError("Invalid validity interval")
        if expires < today:
            return "expired"
    if "denied" in permissions.values():
        return "denied"
    if all(v == "granted" for v in permissions.values()):
        return "recorded_all_permissions"
    return "partial"


def validate_registry(items, revisions, registry, *, today=None):
    today = today or date.today()
    base = prepare_registry(items, revisions)
    if not isinstance(registry, dict) or set(registry) != set(base):
        raise ValueError("Unexpected registry fields")
    if any(registry[k] != base[k] for k in base if k != "scopes"):
        raise ValueError("Stale archive or inventory")
    if not isinstance(registry["scopes"], list) or len(registry["scopes"]) != len(base["scopes"]):
        raise ValueError("Incomplete scope register")
    expected = {r["scope_id"]: r for r in base["scopes"]}
    by_passage = {}
    counts = Counter()
    passages = Counter()
    for row in registry["scopes"]:
        original = expected.pop(row.get("scope_id"), None)
        if original is None or set(row) != set(original):
            raise ValueError("Unknown or repeated scope")
        if any(row[k] != original[k] for k in original if k not in DECISION_FIELDS):
            raise ValueError("Altered scope membership")
        status = validate_decision(row, today)
        counts[status] += 1
        passages[status] += len(row["passage_sha256"])
        decision_sha = fingerprint(row)
        for sha in row["passage_sha256"]:
            by_passage[sha] = dict(status=status, scope_id=row["scope_id"],
                                   decision_sha256=decision_sha, basis=row["basis"])
    summary = dict(version=VERSION, population=base["population"],
                   scopes=len(base["scopes"]), scope_status=dict(sorted(counts.items())),
                   passage_status=dict(sorted(passages.items())), rights_verified=False,
                   training_approved=0, training_started=False)
    return summary, by_passage


def check_accepted(items, revisions, registry, reviewed, *, today=None):
    """Require recorded full permissions for every individually accepted item."""
    from pilot_decisions import reconcile
    items = list(items)
    reconcile(items, reviewed)
    summary, by_passage = validate_registry(items, revisions, registry, today=today)
    links = []
    for row in reviewed:
        if row["decision"] != "accept":
            continue
        sha = row["item"]["sha256"]
        attestation = by_passage[sha]
        if attestation["status"] != "recorded_all_permissions":
            raise ValueError("Accepted passage lacks current recorded permissions")
        if row["rights_basis"].strip() != attestation["basis"].strip():
            raise ValueError("Passage rights basis differs from scope attestation")
        links.append(dict(sha256=sha, scope_id=attestation["scope_id"],
                          decision_sha256=attestation["decision_sha256"]))
    return dict(summary=summary, registry_sha256=fingerprint(registry),
                accepted_links=links, training_started=False, corpus_created=False)


def load_pilot(folder):
    from pilot_triage import collect
    before = archive_revisions(folder)
    selected, flagged, _ = collect(folder)
    if archive_revisions(folder) != before:
        raise ValueError("Source changed during collection")
    return flagged + selected, before


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    q = sub.add_parser("prepare")
    q.add_argument("folder", type=Path)
    q.add_argument("--private-register", type=Path, required=True)
    v = sub.add_parser("verify")
    v.add_argument("folder", type=Path)
    v.add_argument("register", type=Path)
    v.add_argument("--review", type=Path)
    v.add_argument("--private-receipt", type=Path)
    a = p.parse_args()
    items, revisions = load_pilot(a.folder)
    if a.command == "prepare":
        registry = prepare_registry(items, revisions)
        write_private(a.private_register, json.dumps(registry, ensure_ascii=False, indent=2) + "\n")
        summary, _ = validate_registry(items, revisions, registry)
    else:
        registry = json.loads(a.register.read_text(encoding="utf-8"))
        summary, _ = validate_registry(items, revisions, registry)
        if a.review:
            receipt = check_accepted(items, revisions, registry,
                                     json.loads(a.review.read_text(encoding="utf-8")))
            summary["accepted_links"] = len(receipt["accepted_links"])
            if a.private_receipt:
                write_private(a.private_receipt, json.dumps(receipt, indent=2) + "\n")
        elif a.private_receipt:
            raise ValueError("Receipt requires individual review")
    print("AHA_RIGHTS " + json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit("Rights register failed: " + type(exc).__name__)

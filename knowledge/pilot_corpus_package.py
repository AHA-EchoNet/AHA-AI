"""Freeze individually reviewed pilot writing records, not a production corpus.

The pilot deliberately has no test split. No training starts here.
"""
import argparse
from collections import Counter
from datetime import date
import json
import os
from pathlib import Path
import sys

from knowledge import normalize, split_for
from library_readiness import private_destination
from pilot_decisions import reconcile
from pilot_export import export_registered
from pilot_quality_audit import audit, digest, normalized_words
from pilot_rights_registry import check_accepted, fingerprint

VERSION = "4.5"
SPLITS = ("train", "validation")


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def build_package(items, revisions, registry, reviewed, *, confirm_public_content=False, today=None):
    today = today or date.today()
    items = list(items)
    receipt = check_accepted(items, revisions, registry, reviewed, today=today)
    decisions = {r["sha256"]: r for r in reconcile(items, reviewed)["decisions"]}
    accepted = {r["sha256"] for r in receipt["accepted_links"]}
    risk = {r["sha256"]: r for r in audit(items)}
    if any(risk[sha]["level"] == "red" for sha in accepted):
        raise ValueError("Red risk requires remediation and fresh review before packaging")
    if any(risk[sha]["reasons"] and not row["reason"].strip()
           for row in reviewed if row["decision"] == "accept"
           for sha in [row["item"]["sha256"]]):
        raise ValueError("Reason required for accepted quality warning")
    payload = export_registered(items, revisions, registry, reviewed,
                                confirm_public_content=confirm_public_content, today=today)
    original = {r["sha256"]: r for r in items}
    rights = {r["sha256"]: r for r in receipt["accepted_links"]}
    by_split = {s: [] for s in SPLITS}
    evidence = []
    seen_ids, seen_text, seen_words = set(), set(), set()
    for line in payload.splitlines():
        raw = json.loads(line)
        row = normalize(raw)
        sha = raw["origin"]["passage_sha256"]
        item = original[sha]
        split = split_for(row["group_id"])
        if split != item["split"] or split not in SPLITS:
            raise ValueError("Split mismatch")
        word_key = " ".join(normalized_words(item["text"]))
        if (row["id"] in seen_ids or row["fingerprint"] in seen_text
                or (len(word_key.split()) >= 8 and word_key in seen_words)):
            raise ValueError("Duplicate accepted passage")
        seen_ids.add(row["id"])
        seen_text.add(row["fingerprint"])
        seen_words.add(word_key)
        # Trainer-facing input omits reviewer, rights evidence and original locator.
        by_split[split].append(dict(id=row["id"], group_id=row["group_id"],
                                    split=split, kind=row["kind"], language=row["language"],
                                    text=row["text"], fingerprint=row["fingerprint"]))
        evidence.append(dict(id=row["id"], split=split, source=item["source"],
                             archive_sha256=revisions[item["source"]],
                             passage_sha256=sha, rights_scope_id=rights[sha]["scope_id"],
                             rights_decision_sha256=rights[sha]["decision_sha256"],
                             individual_decision_sha256=decisions[sha]["decision_sha256"],
                             risk_level=risk[sha]["level"]))
    if any(not by_split[s] for s in SPLITS):
        raise ValueError("Pilot needs both train and validation records")
    files = {s + ".jsonl": "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n"
                                  for r in sorted(by_split[s], key=lambda r: r["id"]))
             for s in SPLITS}
    files["evidence.json"] = encode(sorted(evidence, key=lambda r: r["id"]))
    manifest = dict(version=VERSION, format="aha-private-writing-pilot-v1",
                    evaluated_on=today.isoformat(), inventory_sha256=registry["inventory_sha256"],
                    registry_sha256=receipt["registry_sha256"],
                    review_sha256=fingerprint(sorted(reviewed, key=lambda r: r["item"]["sha256"])),
                    archive_revisions=dict(revisions), accepted=len(evidence),
                    splits={s: dict(records=len(by_split[s]),
                                    groups=len({r["group_id"] for r in by_split[s]}))
                            for s in SPLITS},
                    sources=dict(sorted(Counter(r["source"] for r in evidence).items())),
                    files={name: dict(sha256=digest(value), bytes=len(value.encode("utf-8")))
                           for name, value in sorted(files.items())},
                    rights_independently_verified=False, held_out_test_available=False,
                    production_ready=False, training_started=False)
    files["manifest.json"] = encode(manifest)
    files["manifest.sha256"] = digest(files["manifest.json"]) + "\n"
    return manifest, files


def write_package(out, files):
    out = private_destination(out)
    if not out.parent.is_dir():
        raise ValueError("Existing private parent required")
    out.mkdir(mode=0o700, exist_ok=False)
    try:
        for name, payload in files.items():
            if name not in ("train.jsonl", "validation.jsonl", "evidence.json",
                            "manifest.json", "manifest.sha256"):
                raise ValueError("Unexpected package file")
            fd = os.open(out / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as f:
                f.write(payload.encode("utf-8"))
    except Exception:
        # Remove only files written in this newly-created private directory.
        for path in out.iterdir():
            path.unlink()
        out.rmdir()
        raise


def verify_package(root, items, revisions, registry, reviewed, *, today=None):
    """Rebuild from original evidence and compare every byte, not just self-hashes."""
    root = Path(root)
    items = list(items)
    today = today or date.today()
    if root.is_symlink() or (root / "manifest.json").is_symlink():
        raise ValueError("Symlink package not allowed")
    raw = (root / "manifest.json").read_bytes()
    manifest = json.loads(raw)
    frozen_date = date.fromisoformat(manifest["evaluated_on"])
    if frozen_date > today:
        raise ValueError("Future package date")
    # Check permission validity now as well as at the original freeze date.
    check_accepted(items, revisions, registry, reviewed, today=today)
    expected, files = build_package(items, revisions, registry, reviewed,
                                    confirm_public_content=True, today=frozen_date)
    if {p.name for p in root.iterdir()} != set(files):
        raise ValueError("Unexpected package contents")
    for name, value in files.items():
        path = root / name
        if path.is_symlink() or not path.is_file() or path.read_bytes() != value.encode("utf-8"):
            raise ValueError("Package evidence or file mismatch")
    return expected


def main():
    from pilot_rights_registry import load_pilot
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    for command in ("freeze", "verify"):
        s = sub.add_parser(command)
        s.add_argument("folder", type=Path)
        s.add_argument("registry", type=Path)
        s.add_argument("review", type=Path)
        s.add_argument("package", type=Path)
        if command == "freeze":
            s.add_argument("--confirm-public-content", action="store_true", required=True)
    a = p.parse_args()
    items, revisions = load_pilot(a.folder)
    registry = json.loads(a.registry.read_text(encoding="utf-8"))
    reviewed = json.loads(a.review.read_text(encoding="utf-8"))
    if a.command == "freeze":
        manifest, files = build_package(items, revisions, registry, reviewed,
                                        confirm_public_content=a.confirm_public_content)
        write_package(a.package, files)
    else:
        manifest = verify_package(a.package, items, revisions, registry, reviewed)
    print("AHA_PILOT_PACKAGE " + json.dumps({k: manifest[k] for k in
          ("version", "accepted", "splits", "sources", "production_ready",
           "training_started", "held_out_test_available")}, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit("Pilot package failed: " + type(exc).__name__)

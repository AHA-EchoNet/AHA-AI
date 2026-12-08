"""Import only individually reviewed Norwegian dictionary definitions."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlparse

from knowledge import clean, normalize

PATH = "knowledge/sprakbibliotek/intake.nb.json"


def verified_sources(entry):
    urls = []
    for source in entry["sources"]:
        if source.get("verification") != "verified":
            continue
        url = clean(source["url"])
        parsed = urlparse(url)
        if parsed.scheme == "https" and parsed.hostname and not parsed.username and not parsed.password:
            urls.append(url)
    return sorted(set(urls))


def export(raw, review):
    if hashlib.sha256(raw).hexdigest() != review["sha256"]:
        raise ValueError("Reviewed source digest mismatch")
    revision = review["revision"]
    if review["path"] != PATH or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Expected pinned dictionary source")
    doc = json.loads(raw)
    if doc["schema_version"] != 1 or not isinstance(doc["entries"], list):
        raise ValueError("Unsupported dictionary schema")
    entries = {}
    for entry in doc["entries"]:
        key = entry["id"]
        if not re.fullmatch(r"sp-\d{5}", key) or key in entries:
            raise ValueError("Invalid or duplicate entry ID")
        entries[key] = entry
    selected = review["entries"]
    if not isinstance(selected, dict) or not selected:
        raise ValueError("Select explicitly reviewed entries")
    rows = []
    for key, decision in sorted(selected.items()):
        if key not in entries:
            raise ValueError(f"Unknown entry: {key}")
        entry = entries[key]
        if entry["status"] != "kildekontrollert":
            raise ValueError(f"Meaning not source checked: {key}")
        if any(decision.get(flag) is not True for flag in
               ("training_approved", "redistribution_approved", "public_content")):
            raise ValueError(f"Rights or privacy review incomplete: {key}")
        source_urls = verified_sources(entry)
        if not source_urls:
            raise ValueError(f"No verified HTTPS source: {key}")
        facts = decision["canonical_fact_ids"]
        if not isinstance(facts, list) or not facts:
            raise ValueError("Reviewed canonical fact IDs required")
        word, definition = clean(entry["headword"]), clean(entry["meaning"])
        row = {
            "id": "aha:sprakbibliotek:" + key, "kind": "language", "language": "nb",
            "title": word, "group_id": clean(decision["group_id"]),
            "canonical_fact_ids": facts, "approved": True, "public_content": True,
            "source": {"url": "https://github.com/EchoNetAHA/AHA-EchoNet/blob/" + revision + "/" + PATH,
                       "revision": revision, "rights": clean(decision["rights"]),
                       "reviewer": clean(decision["reviewer"])},
            "content": {"format": "definition", "term": word, "definition": definition},
            "origin": {"entry_id": key, "verified_source_urls": source_urls},
        }
        normalize(row)
        rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("review", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    rows = export(args.input.read_bytes(), json.loads(args.review.read_text(encoding="utf-8")))
    with args.out.open("x", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Exported {len(rows)} reviewed definitions")


if __name__ == "__main__":
    main()

"""Read-only, reviewed PlaceCard and Fagverket adapters for History Go."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import quote

from knowledge import clean, normalize


def plain(value):
    value = clean(value)
    if re.search(r"<[^>]+>", value):
        raise ValueError("Markup requires a separate reviewed conversion")
    return value


def candidates(doc, layout):
    result = {}

    def add(key, title, text, hints, trace_type):
        key = clean(key)
        if key in result:
            raise ValueError(f"Duplicate source key: {key}")
        result[key] = {"title": clean(title), "text": text, "source_hints": hints,
                       "trace_type": trace_type}

    if layout == "place":
        place_id = clean(doc["id"])
        for field in ("desc", "popupDesc"):
            if field in doc:
                add(f"{place_id}:{field}", doc["name"], plain(doc[field]), [], "place_description")
    elif layout == "fagverk":
        declared = doc.get("claimIds")
        if declared is not None and (not isinstance(declared, list) or any(not isinstance(v, str) or not v.strip() for v in declared)):
            raise ValueError("Invalid declared claim IDs")
        for section in doc["sections"]:
            sid = clean(section["id"])
            paragraphs, claims = section["paragraphs"], section["paragraphClaimIds"]
            if (not isinstance(paragraphs, list) or not isinstance(claims, list)
                    or len(paragraphs) != len(claims)):
                raise ValueError("Paragraph and claim arrays must align")
            traces = section.get("paragraphTraceTypes")
            if traces is not None and (not isinstance(traces, list) or len(traces) != len(paragraphs)):
                raise ValueError("Paragraph trace array must align")
            for index, (paragraph, ids) in enumerate(zip(paragraphs, claims)):
                trace = traces[index] if traces is not None else "legacy_claim_reference"
                if not isinstance(ids, list):
                    raise ValueError("Invalid paragraph claim list")
                if trace == "analytical":
                    if ids:
                        raise ValueError("Analytical paragraph unexpectedly has claim IDs")
                    # Analytical teaching material needs its own review lane.
                    # Never silently turn it into factual training content.
                    continue
                if trace not in (("claim_supported",) if traces is not None else ("legacy_claim_reference",)) or not ids:
                    raise ValueError("Paragraph must have source claim IDs")
                refs = [clean(v) for v in ids]
                if declared is not None and any(v not in declared for v in refs):
                    raise ValueError("Paragraph references undeclared claim")
                add(f"{sid}:p{index+1}", section["title"], plain(paragraph),
                    refs, trace)
        for concept in doc.get("concepts", []):
            add("concept:" + clean(concept["id"]), concept["term"],
                plain(concept["definition"]), [], "concept_definition")
    else:
        raise ValueError("Unsupported layout")
    if not result:
        raise ValueError("No supported content")
    return result


def export(raw, review):
    if hashlib.sha256(raw).hexdigest() != review["sha256"]:
        raise ValueError("Source digest does not match reviewed bytes")
    layout = review["layout"]
    prefixes = {"place": "data/places/", "fagverk": "data/fagverk/"}
    if layout not in prefixes:
        raise ValueError("Unsupported layout")
    path, revision = review["path"], review["revision"]
    if (not re.fullmatch(r"[0-9a-f]{40}", revision)
            or not path.startswith(prefixes[layout]) or not path.endswith(".json")
            or any(p in ("", ".", "..") for p in path.split("/"))):
        raise ValueError("Expected pinned revision and supported source path")
    url = ("https://github.com/Paradispartiet/History-Go/blob/"
           + revision + "/" + quote(path, safe="/"))
    available = candidates(json.loads(raw), layout)
    selected = review["records"]
    if not isinstance(selected, dict) or not selected:
        raise ValueError("Explicit reviewed record selection required")
    rows = []
    for key, decision in sorted(selected.items()):
        if key not in available:
            raise ValueError(f"Unknown reviewed record: {key}")
        if any(decision.get(f) is not True for f in (
                "training_approved", "redistribution_approved", "public_content")):
            raise ValueError(f"Rights or privacy review incomplete: {key}")
        facts = decision["canonical_fact_ids"]
        if not isinstance(facts, list) or not facts:
            raise ValueError("Reviewed canonical fact IDs required")
        record = available[key]
        stable_id = hashlib.sha256((path + "#" + key).encode()).hexdigest()
        row = {"id": f"history-go:{layout}:{stable_id}",
               "kind": "place" if layout == "place" else "subject",
               "language": "nb", "title": record["title"],
               "group_id": clean(decision["group_id"]),
               "canonical_fact_ids": facts,
               "approved": True, "public_content": True,
               "source": {"url": url, "revision": revision,
                          "rights": clean(decision["rights"]),
                          "reviewer": clean(decision["reviewer"])},
               "content": {"text": record["text"]},
               "origin": {"record_key": key, "claim_ids": record["source_hints"],
                          "trace_type": record["trace_type"]}}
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
    print(f"Exported {len(rows)} reviewed records")


if __name__ == "__main__":
    main()

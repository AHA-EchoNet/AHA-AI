"""Export individually reviewed Markdown passages from Skrivekunstakademiet."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import quote

from knowledge import clean, normalize

SUBJECTS = {"skrivekunst", "retorikk", "journalistikk", "avistegning",
            "historieskriving", "klisjefangeriet"}


def source_path(path):
    parts = path.split("/")
    return (len(parts) >= 3 and parts[0] == "fag" and parts[1] in SUBJECTS
            and all(re.fullmatch(r"[a-z0-9_-]+", p) for p in parts[:-1])
            and re.fullmatch(r"[a-z0-9_-]+\.md", parts[-1]))


def export(raw, review):
    if hashlib.sha256(raw).hexdigest() != review["sha256"]:
        raise ValueError("Source digest differs from reviewed bytes")
    path, revision = review["path"], review["revision"]
    if not source_path(path) or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Expected pinned academy teaching file")
    lines = raw.decode("utf-8").splitlines()
    selected = review["passages"]
    if not isinstance(selected, dict) or not selected:
        raise ValueError("Select explicitly reviewed passages")
    rows, spans = [], []
    for key, decision in sorted(selected.items()):
        if not re.fullmatch(r"[a-z0-9_-]+", key):
            raise ValueError("Invalid passage identifier")
        if any(decision.get(flag) is not True for flag in
               ("training_approved", "redistribution_approved", "public_content")):
            raise ValueError(f"Rights or privacy review incomplete: {key}")
        start, end = decision["start_line"], decision["end_line"]
        if (type(start) is not int or type(end) is not int
                or not 1 <= start <= end <= len(lines)):
            raise ValueError(f"Invalid reviewed line range: {key}")
        if any(start <= old_end and old_start <= end for old_start, old_end in spans):
            raise ValueError("Overlapping reviewed passages")
        spans.append((start, end))
        passage = "\n".join(lines[start-1:end])
        passage_sha256 = hashlib.sha256(passage.encode("utf-8")).hexdigest()
        if passage_sha256 != decision["passage_sha256"]:
            raise ValueError(f"Reviewed passage digest mismatch: {key}")
        facts = decision["canonical_fact_ids"]
        if not isinstance(facts, list) or not facts:
            raise ValueError("Reviewed canonical fact IDs required")
        # Preserve exact passage in raw export. The shared builder normalizes whitespace.
        url = ("https://github.com/Paradispartiet/Skrivekunstakademiet/blob/"
               + revision + "/" + quote(path, safe="/") + f"#L{start}-L{end}")
        row = {"id": "aha:writing:" + hashlib.sha256((path+"#"+key).encode()).hexdigest(),
               "kind": "writing", "language": "nb", "title": clean(decision["title"]),
               "group_id": clean(decision["group_id"]), "canonical_fact_ids": facts,
               "approved": True, "public_content": True,
               "source": {"url": url, "revision": revision,
                          "rights": clean(decision["rights"]),
                          "reviewer": clean(decision["reviewer"])},
               "content": {"text": passage},
               "origin": {"passage_id": key, "start_line": start, "end_line": end,
                          "passage_sha256": passage_sha256}}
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
    print(f"Exported {len(rows)} reviewed teaching passages")


if __name__ == "__main__":
    main()

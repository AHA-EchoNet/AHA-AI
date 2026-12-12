"""Aggregate review of NB municipal OCR pages. Never export page text."""
import hashlib
import json
import re
import sys
import tarfile
from collections import Counter


def review(documents):
    counts = Counter()
    languages = Counter()
    seen = set()
    aliases = {"nno": "nn", "nn": "nn", "nynorsk": "nn",
               "nb": "nb", "nob": "nb", "bokmål": "nb"}
    for pages in documents.values():
        counts["documents"] += 1
        for page in pages:
            counts["pages"] += 1
            if not isinstance(page, list):
                counts["unsupported"] += 1
                continue
            strings = [v for v in page if isinstance(v, str)]
            labels = [aliases[v.casefold()] for v in strings if v.casefold() in aliases]
            texts = [v for v in strings if v.casefold() not in aliases and not v.isdecimal()]
            if len(texts) != 1:
                counts["ambiguous_or_empty"] += 1
                continue
            tokens = re.findall(r"\w+", texts[0].casefold())
            if not tokens:
                counts["empty"] += 1
                continue
            key = hashlib.sha256(" ".join(tokens).encode()).digest()
            if key in seen:
                counts["duplicate_pages"] += 1
                counts["duplicate_words"] += len(tokens)
                continue
            seen.add(key)
            languages[labels[0] if len(labels) == 1 else "other"] += len(tokens)
    return {"counts": dict(counts), "unique_page_words": dict(languages),
            "training_approved": 0, "training_started": False}


def inspect(path):
    with open(path, "rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    with tarfile.open(path, "r|gz") as archive:
        result = None
        total = 0
        for i, item in enumerate(archive):
            total += item.size
            if i > 100 or total > 2_000_000_000:
                raise ValueError("Archive limits")
            if item.isdir():
                continue
            if not item.isfile():
                raise ValueError("Unexpected member")
            if item.name.lower().endswith(".json") and item.size > 20_000_000:
                if result is not None:
                    raise ValueError("Multiple payloads")
                with archive.extractfile(item) as stream:
                    result = review(json.load(stream))
        if result is None:
            raise ValueError("Missing payload")
        result["archive_sha256"] = checksum
        return result


if __name__ == "__main__":
    try:
        report = inspect(sys.argv[1])
    except Exception as exc:
        sys.exit("Inspection failed: " + type(exc).__name__)
    print("AHA_SAKSPAPIR " + json.dumps(report))
    if not report["unique_page_words"]:
        sys.exit("No readable pages")

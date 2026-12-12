"""Aggregate-only NB Samtale review and provisional group allocation."""
import hashlib
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path


def profile(rows):
    parent = {}
    records = []
    seen = set()
    languages = Counter()
    speakers = set()
    sources = set()

    def root(key):
        parent.setdefault(key, key)
        while key != parent[key]:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    for row in rows:
        source, speaker, filename, text = (row[k] for k in
            ("source_file_id", "speaker_id", "file_name", "transcription"))
        if not all(isinstance(x, str) and x.strip() for x in (source, speaker, filename)):
            raise ValueError("Invalid metadata")
        if filename in seen or not isinstance(text, str):
            raise ValueError("Duplicate or malformed segment")
        seen.add(filename)
        sources.add(source)
        speakers.add(speaker)
        tokens = re.findall(r"\w+", text.casefold())
        lang = {"bm": "nb", "bokmål": "nb", "nb": "nb", "nn": "nn",
                "nynorsk": "nn"}.get(row["orthography"], "other")
        languages[lang] += len(tokens)
        key = ("source", source)
        parent[root(("speaker", speaker))] = root(key)
        if len(tokens) >= 20:
            parent[root(("text", tuple(tokens)))] = root(key)
        records.append((key, len(tokens)))

    weights = Counter()
    for key, words in records:
        weights[root(key)] += words
    total = sum(weights.values())
    if not total:
        raise ValueError("Empty corpus")
    # Keep whole connected components together, even if ratios cannot be met.
    targets = {"train": .8, "validation": .1, "test": .1}
    assigned = dict.fromkeys(targets, 0)
    for size in sorted(weights.values(), reverse=True):
        split = max(targets, key=lambda name: total * targets[name] - assigned[name])
        assigned[split] += size
    return {"segments": len(records), "recordings": len(sources), "speakers": len(speakers),
            "words": dict(languages), "groups": len(weights), "largest_group": max(weights.values()),
            "provisional_words": assigned, "training_approved": 0, "training_started": False}


def inspect(path):
    with zipfile.ZipFile(path) as archive:
        files = [m for m in archive.infolist() if Path(m.filename).name == "metadata.jsonl"]
        if len(files) != 1 or files[0].file_size > 64_000_000:
            raise ValueError("Unexpected metadata inventory")
        data = archive.read(files[0])
        result = profile(json.loads(line) for line in data.splitlines() if line.strip())
        result["metadata_sha256"] = hashlib.sha256(data).hexdigest()
        return result


if __name__ == "__main__":
    try:
        print("AHA_SAMTALE " + json.dumps(inspect(sys.argv[1]), sort_keys=True))
    except Exception as exc:
        sys.exit("Inspection failed: " + type(exc).__name__)

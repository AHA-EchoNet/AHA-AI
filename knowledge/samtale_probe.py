"""Aggregate-only NB Samtale review and provisional group allocation."""
import hashlib
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path


def isolated_plan(entries):
    """Try deterministic recording partitions and quarantine crossing segments."""
    import random
    sizes = Counter()
    pairs = Counter()
    for source, speaker, words, phrase in entries:
        sizes[source] += words
        pairs[source, speaker] += words
    total = sum(sizes.values())
    rng = random.Random(27)
    targets = {"train": .8, "validation": .1, "test": .1}
    best = None
    for _ in range(256):
        order = sorted(sizes)
        rng.shuffle(order)
        assigned = Counter()
        split = {}
        for source in order:
            name = max(targets, key=lambda k: targets[k] * total - assigned[k])
            split[source] = name
            assigned[name] += sizes[source]
        votes = Counter()
        for (source, speaker), size in pairs.items():
            votes[speaker, split[source]] += size
        owners = {speaker: max(targets, key=lambda k: votes[speaker, k])
                  for _, speaker in pairs}
        retained = dict.fromkeys(targets, 0)
        phrases = {}
        excluded = 0
        for source, speaker, words, phrase in entries:
            name = split[source]
            if owners[speaker] != name or (phrase and phrases.setdefault(phrase, name) != name):
                excluded += 1
                continue
            retained[name] += words
        kept = sum(retained.values())
        loss = total - kept
        deviation = sum(abs(retained[k] - targets[k] * kept) for k in targets)
        score = (sum(n == 0 for n in retained.values()), loss + deviation)
        if best is None or score < best[0]:
            best = score, {"words": retained, "excluded_words": loss,
                           "excluded_segments": excluded, "complete": all(retained.values())}
    return best[1]


def token_profiles(texts):
    import tempfile
    from literature_context_profile import ExactCounter, assemble, fit, load
    profiles = {}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "synthetic"
        assemble(root)
        for size in (512, 1024, 2048, 4096, 8192):
            model = root / f"tokenizer-{size}.json"
            fit(root / "corpus", model, vocab_size=size, allow_demo=True)
            tok, meta = load(model)
            if meta["mode"] != "demo":
                raise ValueError("Expected synthetic tokenizer")
            counter = ExactCounter(tok)
            profiles[size] = {"vocab": tok.vocab_size,
                              "sha256": hashlib.sha256(model.read_bytes()).hexdigest(),
                              "tokens": sum(counter.count(text) + 2 for text in texts)}
            if tok.vocab_size < size:
                break
    return profiles


def profile(rows):
    entries = []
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
        entries.append((source, speaker, len(tokens), tuple(tokens) if len(tokens) >= 20 else None))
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
    return {"isolated_plan": isolated_plan(entries), "segments": len(records), "recordings": len(sources), "speakers": len(speakers),
            "words": dict(languages), "groups": len(weights), "largest_group": max(weights.values()),
            "provisional_words": assigned, "training_approved": 0, "training_started": False}


def inspect(path):
    with zipfile.ZipFile(path) as archive:
        files = [m for m in archive.infolist() if Path(m.filename).name == "metadata.jsonl"]
        if len(files) != 1 or files[0].file_size > 64_000_000:
            raise ValueError("Unexpected metadata inventory")
        data = archive.read(files[0])
        if hashlib.sha256(data).hexdigest() != "30ebe13b4183f89ddec9e10707daa84f4d9a2344dc605fcc5f6c8327436e5e2b":
            raise ValueError("Unexpected metadata digest")
        rows = [json.loads(line) for line in data.splitlines() if line.strip()]
        result = profile(rows)
        result["token_profiles"] = token_profiles([r["transcription"] for r in rows])
        result["metadata_sha256"] = hashlib.sha256(data).hexdigest()
        return result


if __name__ == "__main__":
    try:
        print("AHA_SAMTALE " + json.dumps(inspect(sys.argv[1]), sort_keys=True))
    except Exception as exc:
        sys.exit("Inspection failed: " + type(exc).__name__)

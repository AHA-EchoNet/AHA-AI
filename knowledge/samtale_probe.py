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


def pilot_candidates(rows):
    """Select distinct speakers per recording for private Bokmål review only."""
    from knowledge import split_for
    groups = {}
    for row in rows:
        if row["orthography"] not in ("bm", "nb", "bokmål"):
            continue
        text = row["transcription"]
        tokens = re.findall(r"\w+", text.casefold())
        if len(tokens) < 12 or len(text) > 600 or "\\" in text:
            continue
        source = row["source_file_id"]
        speaker = row["speaker_id"]
        groups.setdefault(source, {}).setdefault(speaker, []).append(
            (" ".join(tokens), row["file_name"], hashlib.sha256(text.encode()).hexdigest()))
    used = set()
    seen = set()
    review = []
    counts = Counter()
    # Prefer speakers who appear in fewer recordings to avoid shared hosts.
    frequency = Counter(s for by_speaker in groups.values() for s in by_speaker)
    for split, goal, quota in (("validation", 3, 7), ("train", 10, 10)):
        eligible = [s for s in groups if split_for("nb-samtale:" + s) == split]
        for source in sorted(eligible, key=lambda s: (len(groups[s]), s)):
            if counts[split] == goal:
                break
            speakers = groups[source]
            for speaker in sorted(speakers, key=lambda s: (frequency[s], s)):
                if speaker in used:
                    continue
                chosen = {}
                for key, filename, sha in sorted(speakers[speaker], key=lambda item: item[1]):
                    if key not in seen:
                        chosen.setdefault(key, {"file_name": filename, "sha256": sha})
                    if len(chosen) == quota:
                        break
                if len(chosen) < quota:
                    continue
                used.add(speaker)
                seen.update(chosen)
                counts[split] += 1
                review.append({"group_id": "nb-samtale:" + source, "split": split,
                               "segments": list(chosen.values()), "training_approved": False,
                               "reviewer": "", "rights": ""})
                break
    return review



def review_flags(text):
    flags = []
    if re.search(r"@|https?://|www\.|\d(?:[\s.-]*\d){7}", text, re.I):
        flags.append("possible_contact_or_identifier")
    if re.search(r"\b(?:jeg heter|navnet mitt er|bor i|født|telefonnummer|adresse)\b", text, re.I):
        flags.append("possible_personal_detail")
    if not text.strip().endswith((".", "!", "?")):
        flags.append("open_ending")
    if re.search(r"\b(\w+)(?:\s+\1){2,}\b", text, re.I):
        flags.append("repetition")
    return flags


def extend_review(rows, original, target=1000):
    from knowledge import split_for
    from collections import deque
    by_name = {r["file_name"]: r for r in rows}
    owners = {}
    selected = {}
    seen = set()
    counts = Counter()
    initial_flags = Counter()
    added_flags = Counter()

    def include(row, split, flags):
        source = "nb-samtale:" + row["source_file_id"]
        speaker = row["speaker_id"]
        text = row["transcription"]
        key = " ".join(re.findall(r"\w+", text.casefold()))
        if key in seen or owners.get(speaker, split) != split:
            return False
        seen.add(key)
        owners[speaker] = split
        counts[split] += 1
        selected.setdefault(source, {"group_id": source, "split": split, "segments": [],
                                     "training_approved": False, "rights": "", "reviewer": ""})
        selected[source]["segments"].append({"file_name": row["file_name"],
            "sha256": hashlib.sha256(text.encode()).hexdigest(), "flags": flags,
            "privacy_reviewed": False, "quality_reviewed": False})
        return True

    for group in original:
        for item in group["segments"]:
            row = by_name[item["file_name"]]
            flags = review_flags(row["transcription"])
            if not include(row, group["split"], flags):
                raise ValueError("Initial inventory overlap")
            initial_flags.update(flags)

    queues = {}
    for row in sorted(rows, key=lambda r: r["file_name"]):
        text = row["transcription"]
        split = split_for("nb-samtale:" + row["source_file_id"])
        if split == "test" or row["orthography"] not in ("bm", "nb", "bokmål"):
            continue
        if len(text) > 600 or "\\" in text or len(re.findall(r"\w+", text)) < 12:
            continue
        flags = review_flags(text)
        if any(f.startswith("possible_") for f in flags):
            continue
        queue = queues.setdefault((split, row["source_file_id"]), deque())
        queue.append((row, flags))

    # Take one segment per recording per pass, reserving validation speakers first.
    for part in ("validation", "train"):
        limit = target // 5 if part == "validation" else target - counts["validation"]
        active = [q for (split, _), q in queues.items() if split == part]
        while active and counts[part] < limit:
            for queue in active:
                while queue:
                    row, flags = queue.popleft()
                    if include(row, part, flags):
                        added_flags.update(flags)
                        break
                if counts[part] >= limit:
                    break
            active = [q for q in active if q]
    return list(selected.values()), {"records": dict(counts), "speakers": len(owners),
            "groups": len(selected), "original_flags": dict(initial_flags),
            "additional_flags": dict(added_flags), "approved": 0}


def inspect(path, review_path=None, expanded=False):
    with zipfile.ZipFile(path) as archive:
        files = [m for m in archive.infolist() if Path(m.filename).name == "metadata.jsonl"]
        if len(files) != 1 or files[0].file_size > 64_000_000:
            raise ValueError("Unexpected metadata inventory")
        data = archive.read(files[0])
        if hashlib.sha256(data).hexdigest() != "30ebe13b4183f89ddec9e10707daa84f4d9a2344dc605fcc5f6c8327436e5e2b":
            raise ValueError("Unexpected metadata digest")
        rows = [json.loads(line) for line in data.splitlines() if line.strip()]
        result = profile(rows)
        candidates = pilot_candidates(rows)
        result["candidate_groups"] = dict(Counter(g["split"] for g in candidates))
        result["candidate_records"] = dict(Counter(g["split"] for g in candidates for _ in g["segments"]))
        inventory, result["review_screen"] = extend_review(rows, candidates)
        if expanded:
            candidates = inventory
        if review_path is not None:
            from literature_intake import write_private
            write_private(review_path, json.dumps(candidates, ensure_ascii=False, indent=2))
        else:
            result["token_profiles"] = token_profiles([r["transcription"] for r in rows])
        result["metadata_sha256"] = hashlib.sha256(data).hexdigest()
        return result


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("--private-review", type=Path)
    parser.add_argument("--expanded", action="store_true")
    args = parser.parse_args()
    try:
        print("AHA_SAMTALE " + json.dumps(inspect(args.archive, args.private_review, args.expanded), sort_keys=True))
    except Exception as exc:
        sys.exit("Inspection failed: " + type(exc).__name__)

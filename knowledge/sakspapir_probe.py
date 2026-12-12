"""Aggregate review of NB municipal OCR pages. Never export page text."""
import hashlib
import json
import re
import sys
import tarfile
from collections import Counter


def review(documents, observe=None, page_observer=None):
    counts = Counter()
    languages = Counter()
    seen = set()
    aliases = {"nno": "nn", "nn": "nn", "nynorsk": "nn",
               "nb": "nb", "nob": "nb", "bokmål": "nb"}
    for document, pages in documents.items():
        counts["documents"] += 1
        for ordinal, page in enumerate(pages, 1):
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
            if observe is not None:
                observe(texts[0])
            language = labels[0] if len(labels) == 1 else "other"
            languages[language] += len(tokens)
            if page_observer is not None:
                page_observer(document, ordinal, language, texts[0])
    return {"counts": dict(counts), "unique_page_words": dict(languages),
            "training_approved": 0, "training_started": False}


def inspect(path, observe=None, page_observer=None):
    with open(path, "rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    if checksum != "fac1f1f3a7409ad4933e282fda1f416fc1f4d2c80fa8acf98d7de1eb815e343e":
        raise ValueError("Archive digest mismatch")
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
                    result = review(json.load(stream), observe, page_observer)
        if result is None:
            raise ValueError("Missing payload")
        result["archive_sha256"] = checksum
        return result


if __name__ == "__main__":
    try:
        import tempfile
        from pathlib import Path
        from literature_context_profile import ExactCounter, assemble, fit, load
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "synthetic"
            assemble(root)
            model = root / "tokenizer.json"
            fit(root / "corpus", model, vocab_size=512, allow_demo=True)
            tok, meta = load(model)
            if meta["mode"] != "demo":
                raise ValueError("Synthetic tokenizer required")
            counter = ExactCounter(tok)
            stats = Counter()

            def measure(text):
                length = counter.count(text) + 2
                stats["pages"] += 1
                stats["tokens_with_bos_eos"] += length
                stats["over_1024"] += length > 1024
                stats["over_4096"] += length > 4096

            report = inspect(sys.argv[1], measure)
            report["tokenizer_sha256"] = hashlib.sha256(model.read_bytes()).hexdigest()
            report["profile"] = dict(stats)
    except Exception as exc:
        sys.exit("Inspection failed: " + type(exc).__name__)
    print("AHA_SAKSPAPIR " + json.dumps(report))
    if not report["unique_page_words"]:
        sys.exit("No readable pages")

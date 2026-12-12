"""Stream ParlaMint-NO TEI into meeting and speech statistics only."""
import hashlib
import json
import re
import sys
import tarfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

TEI = "{http://www.tei-c.org/ns/1.0}"
LANG = "{http://www.w3.org/XML/1998/namespace}lang"
ID = "{http://www.w3.org/XML/1998/namespace}id"


def spoken_text(node):
    yield node.text or ""
    for child in node:
        if child.tag not in {TEI + tag for tag in ("note", "incident", "vocal", "kinesic", "gap", "seg")}:
            yield from spoken_text(child)
        yield child.tail or ""


def meeting(data, counter=None):
    xml = data.decode("utf-8-sig")
    if "\x00" in xml or re.search(r"<!\s*(DOCTYPE|ENTITY)\b", xml, re.I):
        raise ValueError("Unsupported declaration")
    root = ET.fromstring(xml)
    if root.tag != TEI + "TEI":
        return "corpus_root" if root.tag == TEI + "teiCorpus" else "other_root"
    body = root.find(f"{TEI}text/{TEI}body")
    if body is None:
        return "missing_body"
    counts = Counter()
    languages = Counter()

    def visit(node, language):
        language = node.get(LANG, language)
        if node.tag in (TEI + "note", TEI + "incident", TEI + "vocal"):
            return
        if node.tag == TEI + "u":
            counts["speeches"] += 1
            counts["with_speaker"] += bool(node.get("who"))
            for seg in node.iter(TEI + "seg"):
                code = seg.get(LANG, language)
                code = {"nb": "nb", "nn": "nn", "nob": "nb", "nno": "nn"}.get(code, "other")
                text = " ".join([seg.text or ""] + [child.tail or "" for child in seg])
                counts["direct_words"] += len(re.findall(r"\w+", text))
                text = "".join(spoken_text(seg))
                words = len(re.findall(r"\w+", text))
                counts["segments"] += 1
                languages[code] += words
                if counter is not None:
                    length = counter.count(text) + 2
                    counts["segment_tokens_with_bos_eos"] += length
                    counts["over_1024"] += length > 1024
                    counts["over_4096"] += length > 4096
            return
        for child in node:
            visit(child, language)

    visit(body, root.find(TEI + "text").get(LANG, root.get(LANG)))
    return root.get(ID), counts, languages


def inspect(path, counter=None):
    if path.stat().st_size > 300_000_000:
        raise ValueError("Archive size")
    with path.open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    if checksum != "77a2829425bb87ec5d055258afcb59ac361e7d3b99735f659bcd9b7e2e011e90":
        raise ValueError("Unexpected ParlaMint-NO archive")
    total = Counter()
    words = Counter()
    seen = set()
    size = 0
    with tarfile.open(path, "r|gz") as archive:
        for index, item in enumerate(archive):
            size += item.size
            if index >= 15000 or size > 3_000_000_000 or item.size > 64_000_000:
                raise ValueError("Archive limits")
            if item.isdir():
                continue
            if not item.isfile():
                raise ValueError("Unexpected member")
            if not item.name.lower().endswith(".xml"):
                continue
            total["xml"] += 1
            with archive.extractfile(item) as stream:
                data = stream.read()
            try:
                result = meeting(data, counter)
            except (ValueError, ET.ParseError, RecursionError):
                total["blocked"] += 1
                continue
            if isinstance(result, str):
                total[result] += 1
                continue
            identifier, counts, languages = result
            key = identifier or hashlib.sha256(data).hexdigest()
            if key in seen:
                total["duplicates"] += 1
                continue
            seen.add(key)
            total["meetings"] += 1
            total.update(counts)
            words.update(languages)
    return {"sha256": checksum, "counts": dict(total), "words": dict(words),
            "training_approved": 0, "training_started": False}


if __name__ == "__main__":
    try:
        import tempfile
        from literature_context_profile import ExactCounter, assemble, fit, load
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "synthetic"
            assemble(root)
            model = root / "tokenizer.json"
            fit(root / "corpus", model, vocab_size=512, allow_demo=True)
            tok, meta = load(model)
            if meta["mode"] != "demo":
                raise ValueError("Synthetic tokenizer required")
            report = inspect(Path(sys.argv[1]), ExactCounter(tok))
            report["tokenizer_sha256"] = hashlib.sha256(model.read_bytes()).hexdigest()
    except Exception as error:
        sys.exit("Inspection failed: " + type(error).__name__)
    print("AHA_PARLAMINT " + json.dumps(report, sort_keys=True))
    if not sum(report["words"].values()):
        sys.exit("No speech words")

"""Aggregate overlap of normalized whole units across four pinned corpora."""
import hashlib
import json
import re
import sys
import zipfile
from itertools import combinations
from pathlib import Path

import parlamint_probe
import sakspapir_probe
from literature_archive_probe import PINNED_SHA256
from literature_intake import archive_bytes, digest, passages, review_queue, xml_members


def fingerprint(text):
    words = re.findall(r"\w+", text.casefold())
    if len(words) >= 20:
        return hashlib.sha256(" ".join(words).encode()).digest()


def overlaps(groups):
    return {a + "_" + b: len(groups[a] & groups[b]) for a, b in combinations(sorted(groups), 2)}


def audit(folder):
    groups = {name: set() for name in ("municipal", "speech", "literature", "parliament")}

    def add(name, text):
        key = fingerprint(text)
        if key is not None:
            groups[name].add(key)

    sakspapir_probe.inspect(folder / "municipal", lambda text: add("municipal", text))
    with zipfile.ZipFile(folder / "speech") as archive:
        files = [m for m in archive.infolist() if Path(m.filename).name == "metadata.jsonl"]
        if len(files) != 1 or files[0].file_size > 64000000:
            raise ValueError("Metadata inventory")
        data = archive.read(files[0])
        if digest(data) != "30ebe13b4183f89ddec9e10707daa84f4d9a2344dc605fcc5f6c8327436e5e2b":
            raise ValueError("Metadata mismatch")
        for line in data.splitlines():
            if line.strip():
                add("speech", json.loads(line)["transcription"])

    raw = archive_bytes(folder / "literature")
    if digest(raw) != PINNED_SHA256:
        raise ValueError("Literature mismatch")
    included = {w["path"] for w in review_queue(raw)["works"]}
    for path, xml in xml_members(raw):
        if path in included:
            for row in passages(xml)[0]:
                add("literature", row["text"])

    class SegmentObserver:
        def count(self, text):
            add("parliament", text)
            # The parser's optional token statistics are discarded in this audit.
            return 0

    result = parlamint_probe.inspect(folder / "parliament", SegmentObserver())
    if result["counts"]["segments"] != 1481394 or not all(groups.values()):
        raise ValueError("Incomplete source coverage")
    return {"unique_units": {key: len(value) for key, value in groups.items()},
            "shared_units": overlaps(groups), "training_started": False}


if __name__ == "__main__":
    try:
        print("AHA_OVERLAP " + json.dumps(audit(Path(sys.argv[1]))))
    except Exception as exc:
        sys.exit("Inspection failed: " + type(exc).__name__)

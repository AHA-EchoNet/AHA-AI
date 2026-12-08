import copy
import hashlib
import tempfile
import json
import unittest
from pathlib import Path

from aha_writing import export
from knowledge import build


class WritingTests(unittest.TestCase):
    def setUp(self):
        self.raw = b"# Demo\n\nOriginal synthetic example.\n\nExcluded passage.\n"
        self.decision = {
            "title": "Demo", "start_line": 3, "end_line": 3,
            "passage_sha256": hashlib.sha256(b"Original synthetic example.").hexdigest(),
            "training_approved": True, "redistribution_approved": True,
            "public_content": True, "rights": "Synthetic fixture", "reviewer": "test",
            "group_id": "demo-topic-15", "canonical_fact_ids": ["demo:writing"]}
        self.review = {"sha256": hashlib.sha256(self.raw).hexdigest(),
                       "revision": "a"*40, "path": "fag/skrivekunst/undervisning.md",
                       "passages": {"demo": self.decision}}

    def test_only_selected_passage(self):
        row = export(self.raw, self.review)[0]
        self.assertEqual(row["kind"], "writing")
        self.assertEqual(row["content"]["text"], "Original synthetic example.")
        self.assertTrue(row["source"]["url"].endswith("#L3-L3"))

    def test_changed_source(self):
        with self.assertRaises(ValueError):
            export(self.raw+b"New text", self.review)

    def test_changed_passage(self):
        self.decision["passage_sha256"] = "0"*64
        with self.assertRaises(ValueError):
            export(self.raw, self.review)

    def test_rights(self):
        self.decision["redistribution_approved"] = False
        with self.assertRaises(ValueError):
            export(self.raw, self.review)

    def test_range(self):
        self.decision["end_line"] = 99
        with self.assertRaises(ValueError):
            export(self.raw, self.review)

    def test_overlap(self):
        self.review["passages"]["other"] = copy.deepcopy(self.decision)
        with self.assertRaises(ValueError):
            export(self.raw, self.review)

    def test_unpinned(self):
        self.review["revision"] = "main"
        with self.assertRaises(ValueError):
            export(self.raw, self.review)

    def test_path_traversal(self):
        self.review["path"] = "fag/skrivekunst/../private.md"
        with self.assertRaises(ValueError):
            export(self.raw, self.review)

    def test_missing_facts(self):
        self.decision["canonical_fact_ids"] = []
        with self.assertRaises(ValueError):
            export(self.raw, self.review)

    def test_build_preserves_line_reference(self):
        row = export(self.raw, self.review)[0]
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"input.jsonl"
            p.write_text(json.dumps(row)+"\n", encoding="utf-8")
            out = Path(tmp)/"out"
            build([p], out)
            result = json.loads((out/"test.jsonl").read_text())
            self.assertEqual(result["source"]["url"], row["source"]["url"])
            self.assertEqual((out/"search.jsonl").read_text(), "")


if __name__ == "__main__":
    unittest.main()

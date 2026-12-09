import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from aha_language import PATH, export
from knowledge import normalize, build


class LanguageTests(unittest.TestCase):
    def setUp(self):
        self.entry = {"id": "sp-00001", "headword": "demoord",
                      "meaning": "Et oppdiktet ord for testing.",
                      "status": "kildekontrollert",
                      "sources": [{"verification": "verified", "url": "https://example.invalid/demo"}]}
        self.doc = {"schema_version": 1, "entries": [self.entry]}
        self.review = {"revision": "a"*40, "path": PATH, "entries": {
            "sp-00001": {"training_approved": True, "redistribution_approved": True,
                         "public_content": True, "rights": "Synthetic fixture",
                         "reviewer": "test", "group_id": "demo-topic-15",
                         "canonical_fact_ids": ["demo:word"]}}}

    def run_export(self):
        raw = json.dumps(self.doc).encode()
        self.review["sha256"] = hashlib.sha256(raw).hexdigest()
        return export(raw, self.review)

    def test_definition(self):
        row = self.run_export()[0]
        self.assertEqual(normalize(row)["text"], "demoord (nb): Et oppdiktet ord for testing.")
        self.assertEqual(row["origin"]["verified_source_urls"], ["https://example.invalid/demo"])

    def test_candidate_rejected(self):
        self.entry["status"] = "kandidat"
        with self.assertRaises(ValueError):
            self.run_export()

    def test_unverified_source(self):
        self.entry["sources"][0]["verification"] = "pending"
        with self.assertRaises(ValueError):
            self.run_export()

    def test_rights_required(self):
        self.review["entries"]["sp-00001"]["training_approved"] = False
        with self.assertRaises(ValueError):
            self.run_export()

    def test_unselected_candidate_excluded(self):
        self.doc["entries"].append(dict(self.entry, id="sp-00002", status="kandidat"))
        self.assertEqual(len(self.run_export()), 1)

    def test_duplicate_id(self):
        self.doc["entries"].append(copy.deepcopy(self.entry))
        with self.assertRaises(ValueError):
            self.run_export()

    def test_digest_mismatch(self):
        self.review["sha256"] = "0"*64
        with self.assertRaises(ValueError):
            export(json.dumps(self.doc).encode(), self.review)

    def test_empty_fact_ids(self):
        self.review["entries"]["sp-00001"]["canonical_fact_ids"] = []
        with self.assertRaises(ValueError):
            self.run_export()

    def test_translation_still_supported(self):
        row = self.run_export()[0]
        row["content"] = {"term": "demoord", "translation": "demo word", "target_language": "en"}
        self.assertEqual(normalize(row)["text"], "demoord (nb) = demo word (en).")

    def test_build_excludes_test_group(self):
        row = self.run_export()[0]
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"input.jsonl"
            p.write_text(json.dumps(row)+"\n", encoding="utf-8")
            out = Path(tmp)/"out"
            build([p], out)
            self.assertEqual((out/"train.jsonl").read_text(), "")
            self.assertEqual((out/"search.jsonl").read_text(), "")
            self.assertEqual(len((out/"test.jsonl").read_text().splitlines()), 1)


if __name__ == "__main__":
    unittest.main()

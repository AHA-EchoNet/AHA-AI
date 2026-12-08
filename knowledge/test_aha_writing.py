import copy
import hashlib
import tempfile
import json
import unittest
from pathlib import Path

from aha_writing import export
from aha_tokenizer import checked_split
from freeze_corpus import freeze, verify
from knowledge import build, search

DEMO = Path(__file__).parent / "examples" / "demo.jsonl"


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

    def test_exact_citations_survive_freeze_and_retrieval_after_dedup(self):
        self.decision["group_id"] = "demo-topic-0"
        first = export(self.raw, self.review)[0]
        other = copy.deepcopy(self.review)
        other["path"] = "fag/skrivekunst/annen-leksjon.md"
        other["revision"] = "b" * 40
        relocated = b"Introduksjon.\n" + self.raw
        other["sha256"] = hashlib.sha256(relocated).hexdigest()
        passage = other["passages"].pop("demo")
        passage.update(start_line=4, end_line=4,
                       canonical_fact_ids=["demo:alternate-reference"])
        other["passages"]["alternative"] = passage
        second = export(relocated, other)[0]
        second["origin"]["internal_note"] = "Excluded metadata must remain outside outputs."
        second["origin"]["verified_source_urls"] = ["https://example.invalid/not-a-writing-field"]
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"input.jsonl"
            p.write_text("".join(json.dumps(r)+"\n" for r in [first, second]), encoding="utf-8")
            out = Path(tmp)/"corpus"
            manifest = freeze([DEMO, p], out, demo=True)
            self.assertEqual(verify(out)["files"], manifest["files"])
            self.assertEqual(manifest["report"]["duplicates_removed"], 1)
            results = search(out/"retrieval/search.jsonl", "Original synthetic example")
            rows = [r for r in results if r["text"] == "Original synthetic example."]
            self.assertEqual(len(rows), 1)
            evidence = {ev["origin"]["passage_id"]: ev for ev in rows[0]["evidence"]}
            self.assertEqual(set(evidence), {"demo", "alternative"})
            self.assertEqual(evidence["demo"], {"source": first["source"], "origin": first["origin"]})
            self.assertEqual(evidence["alternative"]["source"], second["source"])
            self.assertEqual(evidence["alternative"]["origin"],
                             {"passage_id":"alternative", "start_line":4, "end_line":4,
                              "passage_sha256": passage["passage_sha256"]})
            trainer = [json.loads(line) for line in (out/"trainer/train.jsonl").read_text().splitlines()]
            merged = next(r for r in trainer if r["text"] == "Original synthetic example.")
            self.assertEqual(merged["canonical_fact_ids"], ["demo:alternate-reference", "demo:writing"])
            self.assertEqual(merged["text"], first["content"]["text"])
            self.assertEqual(merged["evidence"], rows[0]["evidence"])
            _, _, model_texts, _ = checked_split(out, "train")
            self.assertEqual(model_texts.count(first["content"]["text"]), 1)
            self.assertFalse(any("#L3-L3" in text or "#L4-L4" in text for text in model_texts))


if __name__ == "__main__":
    unittest.main()

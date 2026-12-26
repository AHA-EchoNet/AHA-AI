import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from historygo_text import candidates, export
from knowledge import build


class HistoryGoTextTests(unittest.TestCase):
    def setUp(self):
        self.doc = {"id": "demo", "name": "Demo bridge",
                    "desc": "A bridge opened in 1900.",
                    "popupDesc": "A demonstration bridge opened in 1900.",
                    "coordNote": "Not selected", "image": "not selected"}
        self.decision = {"training_approved": True, "redistribution_approved": True,
                         "public_content": True, "reviewer": "test",
                         "rights": "Synthetic fixture", "group_id": "demo-topic-15",
                         "canonical_fact_ids": ["demo:bridge"]}
        self.review = {"layout": "place", "path": "data/places/demo.json",
                       "revision": "a"*40, "records": {"demo:desc": self.decision}}

    def run_export(self):
        raw = json.dumps(self.doc).encode()
        self.review["sha256"] = hashlib.sha256(raw).hexdigest()
        return export(raw, self.review)

    def fagverk(self):
        self.doc = {"sections": [{"id": "s", "title": "Lesson",
                    "paragraphs": ["The first paragraph.", "The second paragraph."],
                    "paragraphClaimIds": [["source:1"], ["source:2"]]}],
                    "concepts": [{"id": "c", "term": "Concept", "definition": "Definition."}]}
        self.review.update(layout="fagverk", path="data/fagverk/demo.json",
                           records={"s:p1": self.decision})

    def test_place_selects_only_reviewed_field(self):
        rows = self.run_export()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["kind"], "place")
        self.assertEqual(rows[0]["content"]["text"], self.doc["desc"])
        self.assertNotIn("coordNote", rows[0]["content"])

    def test_fagverk_paragraph(self):
        self.fagverk()
        row = self.run_export()[0]
        self.assertEqual(row["kind"], "subject")
        self.assertEqual(row["origin"]["claim_ids"], ["source:1"])
        self.assertEqual(row["canonical_fact_ids"], ["demo:bridge"])

    def test_fagverk_concept(self):
        self.fagverk()
        self.review["records"] = {"concept:c": self.decision}
        self.assertEqual(self.run_export()[0]["content"]["text"], "Definition.")

    def test_reviewed_concept_trace_survives_normalization(self):
        from knowledge import normalize
        self.fagverk()
        self.review["records"] = {"concept:c": self.decision}
        normalized = normalize(self.run_export()[0])
        self.assertEqual(normalized["evidence"][0]["origin"],
                         {"record_key":"concept:c","claim_ids":[],"trace_type":"concept_definition"})
        self.review["records"] = {"s:p1": self.decision}
        self.assertEqual(normalize(self.run_export()[0])["evidence"][0]["origin"]["trace_type"],
                         "legacy_claim_reference")

    def test_concept_trace_does_not_relabel_other_source(self):
        from knowledge import normalize
        self.fagverk()
        row=self.run_export()[0]
        row["origin"]["trace_type"]="concept_definition"
        with self.assertRaises(ValueError):
            normalize(row)
        self.review["records"]={"concept:c":self.decision}
        row=self.run_export()[0]
        row["origin"]["trace_type"]="analytical"
        with self.assertRaises(ValueError):
            normalize(row)

    def test_explicit_analytical_passages_are_not_fact_candidates(self):
        self.fagverk()
        s = self.doc["sections"][0]
        s["paragraphs"].insert(0, "Interpretation requires separate review.")
        s["paragraphClaimIds"].insert(0, [])
        s["paragraphTraceTypes"] = ["analytical", "claim_supported", "claim_supported"]
        self.doc["claimIds"] = ["source:1", "source:2"]
        records = candidates(self.doc, "fagverk")
        self.assertEqual(set(records), {"s:p2", "s:p3", "concept:c"})
        self.assertEqual(records["s:p2"]["trace_type"], "claim_supported")
        from source_review import prepare
        queue = prepare(json.dumps(self.doc).encode(), "fagverk", "Paradispartiet/History-Go", "a"*40, "data/fagverk/demo.json")
        self.assertEqual(queue["excluded_candidates"], 1)
        self.assertEqual(set(queue["records"]), set(records))
        self.review["records"] = {"s:p2": self.decision}
        self.assertEqual(self.run_export()[0]["origin"]["trace_type"], "claim_supported")
        self.review["records"] = {"s:p1": self.decision}
        with self.assertRaises(ValueError):
            self.run_export()

    def test_trace_mismatch_and_unknown_claim_block(self):
        self.fagverk()
        s = self.doc["sections"][0]
        for trace in (["analytical", "claim_supported"], ["claim_supported"], ["unknown", "claim_supported"], ["legacy_claim_reference", "claim_supported"]):
            s["paragraphTraceTypes"] = trace
            with self.assertRaises(ValueError):
                candidates(self.doc, "fagverk")
        s["paragraphTraceTypes"] = ["claim_supported", "claim_supported"]
        self.doc["claimIds"] = ["source:1"]
        with self.assertRaisesRegex(ValueError, "undeclared"):
            candidates(self.doc, "fagverk")

    def test_legacy_empty_claim_list_is_not_implicitly_analytical(self):
        self.fagverk()
        self.doc["sections"][0]["paragraphClaimIds"][0] = []
        with self.assertRaises(ValueError):
            candidates(self.doc, "fagverk")

    def test_claim_alignment(self):
        self.fagverk()
        self.doc["sections"][0]["paragraphClaimIds"].pop()
        with self.assertRaises(ValueError):
            self.run_export()

    def test_markup(self):
        self.doc["desc"] = "<p>Unreviewed conversion</p>"
        with self.assertRaises(ValueError):
            self.run_export()

    def test_unapproved_redistribution(self):
        self.decision["redistribution_approved"] = False
        with self.assertRaises(ValueError):
            self.run_export()

    def test_missing_facts(self):
        self.decision["canonical_fact_ids"] = []
        with self.assertRaises(ValueError):
            self.run_export()

    def test_bad_digest(self):
        self.review["sha256"] = "0"*64
        with self.assertRaises(ValueError):
            export(json.dumps(self.doc).encode(), self.review)

    def test_path_traversal(self):
        self.review["path"] = "data/places/../quiz/demo.json"
        with self.assertRaises(ValueError):
            self.run_export()

    def test_unknown_field(self):
        self.review["records"] = {"demo:coordNote": self.decision}
        with self.assertRaises(ValueError):
            self.run_export()

    def test_build_keeps_test_group_out_of_search(self):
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

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from source_review import prepare, approved_export, batch_import

REV="a"*40
REPO="Paradispartiet/Skrivekunstakademiet"
PATH="fag/skrivekunst/undervisning.md"
RAW="# Tema\nOriginalt testavsnitt.\n## Neste\nEt nytt avsnitt.\n".encode()


class ReviewTests(unittest.TestCase):
    def review(self):
        return prepare(RAW,"writing",REPO,REV,PATH)

    def test_metadata_only_pending(self):
        q=self.review()
        self.assertEqual(len(q["passages"]),2)
        self.assertNotIn("Originalt testavsnitt",json.dumps(q))
        self.assertTrue(all(d["training_approved"] is False for d in q["passages"].values()))
        with self.assertRaisesRegex(ValueError,"No explicitly approved"):
            approved_export(RAW,q)

    def test_partial_approval_rejected(self):
        q=self.review()
        q["passages"]["lines-1-2"]["training_approved"]=True
        with self.assertRaisesRegex(ValueError,"Partial approval"):
            approved_export(RAW,q)

    def approve(self,q):
        q["passages"]["lines-1-2"].update(training_approved=True,
            redistribution_approved=True,public_content=True,title="Test",
            rights="Synthetic test permission",reviewer="test reviewer",
            group_id="test-group",canonical_fact_ids=["test-fact"])

    def test_selected_only(self):
        q=self.review()
        self.approve(q)
        rows=approved_export(RAW,q)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["content"]["text"],"# Tema\nOriginalt testavsnitt.")
        self.assertNotIn("Et nytt avsnitt",rows[0]["content"]["text"])

    def test_source_mismatch(self):
        q=self.review()
        self.approve(q)
        with self.assertRaisesRegex(ValueError,"mismatch"):
            approved_export(RAW+b" ",q)
        q["repository"]="Other/repo"
        with self.assertRaises(ValueError):
            approved_export(RAW,q)

    def test_batch_requires_full_production_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            src=root/"source";src.write_bytes(RAW)
            review=root/"review.json";q=self.review();self.approve(q)
            review.write_text(json.dumps(q))
            with self.assertRaises(ValueError):
                batch_import([(src,review),(src,review)],root/"out")
            self.assertFalse((root/"out").exists())
            # A single source group cannot satisfy all required splits.
            with self.assertRaises(ValueError):
                batch_import([(src,review)],root/"out")
            self.assertFalse((root/"out").exists())

    def test_fagverk_queue_exposes_trace_without_exporting_text(self):
        doc={"sections":[{"id":"s","title":"Test","paragraphs":["Synthetic paragraph."],
                          "paragraphClaimIds":[["claim-1"]]}],
             "concepts":[{"id":"x","term":"Test","definition":"Synthetic definition."}]}
        raw=json.dumps(doc).encode()
        q=prepare(raw,"fagverk","Paradispartiet/History-Go",REV,"data/fagverk/demo.json")
        rec=q["records"]
        self.assertEqual(rec["s:p1"]["candidate_trace"]["type"],"legacy_claim_reference")
        self.assertEqual(rec["s:p1"]["candidate_trace"]["source_claim_ids"],["claim-1"])
        self.assertEqual(rec["concept:x"]["candidate_trace"]["type"],"concept_definition")
        self.assertEqual(rec["concept:x"]["candidate_trace"]["source_claim_ids"],[])
        self.assertNotIn("Synthetic definition.",json.dumps(q))
        decision=rec["concept:x"]
        decision.update(training_approved=True,redistribution_approved=True,public_content=True,
                        rights="Synthetic fixture",reviewer="Test",group_id="synthetic",canonical_fact_ids=["fixture:x"])
        self.assertEqual(approved_export(raw,q)[0]["origin"]["trace_type"],"concept_definition")
        decision["candidate_trace"]["type"]="claim_supported"
        with self.assertRaisesRegex(ValueError,"candidate trace mismatch"):
            approved_export(raw,q)

    def test_dictionary_pending_excludes_unverified(self):
        doc={"schema_version":1,"entries":[
            {"id":"sp-00001","status":"kildekontrollert","sources":[{"verification":"verified","url":"https://example.org"}]},
            {"id":"sp-00002","status":"kandidat","sources":[]}]}
        q=prepare(json.dumps(doc).encode(),"language","EchoNetAHA/AHA-EchoNet",REV,
                  "knowledge/sprakbibliotek/intake.nb.json")
        self.assertEqual(list(q["entries"]),["sp-00001"])
        self.assertEqual(q["excluded_candidates"],1)


if __name__=="__main__":
    unittest.main()

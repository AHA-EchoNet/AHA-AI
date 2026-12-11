import json
import unittest
from collections import Counter
from pathlib import Path
from academy_pilot import prepare,attach,PILOT
from training_academy import TASKS
from knowledge import split_for

class PilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle=prepare()
    def test_all_96_drafts_bound_to_train_only(self):
        b=self.bundle
        self.assertEqual(b["draft_examples"],96)
        self.assertEqual(b["selected_sources"],16)
        self.assertEqual(Counter(r["skill"] for r in b["briefs"]),{k:16 for k in TASKS})
        for r in b["briefs"]:
            self.assertEqual(split_for(r["group_id"]),"train")
            self.assertTrue(r["question"] and r["answer"] and r["explanation"])
            self.assertTrue(all(r["source_text"].count(q)==1 for q in r["evidence_quotes"]))
    def test_no_fabricated_review(self):
        self.assertEqual(self.bundle["approved_examples"],0)
        for r in self.bundle["briefs"]:
            self.assertEqual(r["reviewer"],"")
            self.assertTrue(all(r[k] is False for k in ("training_approved","redistribution_approved","public_content")))
            self.assertTrue(all(v is False for v in r["checks"].values()))
    def test_reject_forged_approval_quote_and_duplicate(self):
        for key,val in [("training_approved",True),("reviewer","not-a-review"),
                        ("evidence_quotes",["This text is not in the source."])]:
            p=json.loads(PILOT.read_text(encoding="utf-8"));p["examples"][0][key]=val
            with self.assertRaises(ValueError):attach(self.bundle,p)
        p=json.loads(PILOT.read_text(encoding="utf-8"));p["examples"].append(p["examples"][0])
        with self.assertRaises(ValueError):attach(self.bundle,p)
    def test_missing_skill_and_nontraining_source(self):
        p=json.loads(PILOT.read_text(encoding="utf-8"));p["examples"].pop()
        with self.assertRaises(ValueError):attach(self.bundle,p)
        p=json.loads(PILOT.read_text(encoding="utf-8"));p["examples"][0]["source_id"]="passage:observasjon:text"
        with self.assertRaises(ValueError):attach(self.bundle,p)
    def test_external_metadata_has_no_approval(self):
        p=Path(__file__).parent/"academy-sprakbanken-candidates-1.1.json"
        d=json.loads(p.read_text(encoding="utf-8"))
        self.assertEqual(len(d["sources"]),4)
        self.assertEqual(d["records_imported"],0)
        for r in d["sources"]:
            self.assertIs(r["training_approved"],False)
            self.assertIs(r["download_approved"],False)
            self.assertIsNone(r["content_sha256"])
if __name__=="__main__":unittest.main()

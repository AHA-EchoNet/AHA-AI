import json
import unittest
from collections import Counter
from academy_expansion import prepare,domain_rows,DRAFTS,EVIDENCE_SOURCES,EVIDENCE_DRAFTS
from academy_pilot import PILOT
from academy_draft_quality import triage
from training_academy import TASKS
from knowledge import split_for

class AcademyExpansionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.bundle=prepare()
    def test_192_complete_drafts_and_source_group_coverage(self):
        b=self.bundle
        self.assertEqual(b["draft_examples"],192)
        self.assertEqual(b["selected_sources"],32)
        self.assertEqual(Counter(r["skill"] for r in b["briefs"]),{k:32 for k in TASKS})
        self.assertTrue(all(split_for(r["group_id"])=="train" for r in b["briefs"]))
        self.assertEqual(len({r["source_id"] for r in b["briefs"]}),32)
    def test_original_96_unchanged(self):
        original=json.loads(PILOT.read_text(encoding="utf-8"))["examples"]
        actual={(r["source_id"],r["skill"]):r for r in self.bundle["briefs"]}
        for r in original:
            self.assertEqual(r,{k:actual[(r["source_id"],r["skill"])][k] for k in r})
    def test_prior_domain_drafts_preserved_and_evidence_coverage(self):
        old=json.loads(DRAFTS.read_text(encoding="utf-8"))["examples"]
        new=json.loads(EVIDENCE_DRAFTS.read_text(encoding="utf-8"))["examples"]
        actual={(r["source_id"],r["skill"]):r for r in self.bundle["briefs"]}
        self.assertEqual(len(old),72)
        self.assertEqual(len(new),24)
        self.assertEqual(len(list(domain_rows(EVIDENCE_SOURCES,4))),4)
        for row in old+new:
            self.assertEqual(row,{k:actual[(row["source_id"],row["skill"])][k] for k in row})
        self.assertEqual(Counter(r["skill"] for r in new),{k:4 for k in TASKS})
    def test_all_new_quotes_bound_and_no_approvals(self):
        rows=[r for r in self.bundle["briefs"] if r["source_id"].startswith("academy-domain:")]
        self.assertEqual(len(rows),96)
        self.assertEqual(len(list(domain_rows())),12)
        for r in rows:
            self.assertTrue(all(r["source_text"].count(q)==1 for q in r["evidence_quotes"]))
            self.assertFalse(r["training_approved"])
            self.assertEqual(r["reviewer"],"")
    def test_triage_covers_full_expansion_without_certification(self):
        report=triage(self.bundle)
        self.assertEqual(report["drafts"],192)
        self.assertEqual(len(set(report["review_order"])),192)
        self.assertFalse(report["semantic_quality_verified"])
        self.assertEqual(report["training_approved"],0)
if __name__=="__main__":unittest.main()

import copy
import unittest
from academy_pilot import prepare
from academy_draft_quality import triage,shingles,similarity

class TriageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.bundle=prepare()
    def test_all_drafts_reviewed_not_certified(self):
        r=triage(self.bundle)
        self.assertEqual(r["drafts"],96)
        self.assertEqual(len(set(r["review_order"])),96)
        self.assertFalse(r["semantic_quality_verified"])
        self.assertEqual(r["training_approved"],0)
    def test_duplicate_answer_flag_and_priority(self):
        b=copy.deepcopy(self.bundle)
        a,c=b["briefs"][:2]
        c["answer"]=a["answer"]
        r=triage(b)
        self.assertTrue(any(f["type"]=="near_duplicate_answer" and set(f["ids"])=={a["id"],c["id"]} for f in r["flags"]))
        self.assertIn(r["review_order"][0],{i for f in r["flags"] for i in f["ids"]})
    def test_high_copy_overlap_flag(self):
        b=copy.deepcopy(self.bundle)
        a=b["briefs"][0];a["answer"]=a["source_text"]
        self.assertTrue(any(f["type"]=="high_source_phrase_overlap" and a["id"] in f["ids"] for f in triage(b)["flags"]))
    def test_reject_pretended_review(self):
        b=copy.deepcopy(self.bundle);b["briefs"][0]["checks"]["grounded"]=True
        with self.assertRaises(ValueError):triage(b)
    def test_shingle_similarity(self):
        self.assertEqual(similarity(shingles("En liten norsk prøve."),shingles("EN liten norsk prøve!")),1)
        self.assertEqual(similarity(set(),set()),0)
if __name__=="__main__":unittest.main()

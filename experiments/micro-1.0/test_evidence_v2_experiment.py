import unittest
from evidence_v2_experiment import score
from norwegian_evidence_v2 import records
from knowledge import split_for

class EvidenceScoreTests(unittest.TestCase):
    def setUp(self):
        self.rows=[{"id":r["id"],"qa":r["content"]} for r in records()
                   if split_for(r["group_id"])=="test"]

    def test_oracle_and_no_source_abstention(self):
        answers={r["qa"]["question"]:r["qa"]["answer"] for r in self.rows}
        def predict(prompt):
            answer=next((v for k,v in answers.items() if k in prompt),"ukjent")
            return {"continuation":answer,"valid_utf8":True}
        r=score(self.rows,predict)
        f=r["full_source"]
        self.assertEqual(f["correct_against_original_gold"],192)
        self.assertEqual(f["complete_contrast_pairs"],48)
        self.assertEqual(f["missing_person_correct"],48)
        self.assertEqual(f["missing_attribute_correct"],48)
        self.assertEqual(r["no_source"]["unknown_answers"],192)
        self.assertEqual(r["no_source"]["correct_against_original_gold"],96)
        self.assertEqual(r["no_source"]["complete_contrast_pairs"],0)

    def test_always_unknown_cannot_pass_contrast(self):
        r=score(self.rows,lambda prompt:{"continuation":"ukjent","valid_utf8":True})
        self.assertEqual(r["full_source"]["complete_contrast_pairs"],0)
        self.assertEqual(r["full_source"]["answerable_correct"],0)
        self.assertEqual(r["full_source"]["unknown_answers"],192)

import unittest
from domain_reading_experiment import score
from norwegian_domain_reading import records,SEP
from knowledge import split_for

class DomainScoreTests(unittest.TestCase):
    def test_full_source_vs_question_only(self):
        raw=[r for r in records() if split_for(r["group_id"])=="test"]
        rows=[{"id":r["id"],"qa":r["content"]} for r in raw]
        answers={r["qa"]["question"]:r["qa"]["answer"] for r in rows}
        def predict(prompt):
            answer=next((v for k,v in answers.items() if k in prompt),"ukjent")
            return {"continuation":answer,"valid_utf8":True}
        r=score(rows,predict)
        self.assertEqual(r["full_source"]["correct"],72)
        self.assertEqual(r["full_source"]["complete_contrast_pairs"],24)
        self.assertEqual(r["question_only"]["correct"],24)
        self.assertEqual(r["question_only"]["complete_contrast_pairs"],0)

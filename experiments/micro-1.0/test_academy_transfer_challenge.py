import unittest
from academy_transfer_challenge import audit,pairs,tasks
from academy_transfer_diagnostic import diagnostic
from academy_content_ranker import prompt
from academy_context_pair_training import pair_metrics

class TransferChallengeTests(unittest.TestCase):
    def test_inventory(self):
        a=audit()
        self.assertEqual(a["pairs"],21)
        self.assertEqual(a["tasks"],42)
        self.assertEqual(set(a["kinds"].values()),{3})
    def test_controls_identical(self):
        for p in pairs():
            a,b=p["tasks"]
            for o in a["options"]:
                self.assertEqual(prompt(a,o,ablate=True),prompt(b,o,ablate=True))
                self.assertNotEqual(prompt(a,o),prompt(b,o))
    def test_constant_prediction_fails(self):
        rows=[dict(id=t["id"],answer=0,correct=t["correct"]==0) for t in tasks()]
        self.assertEqual(pair_metrics(dict(rows=rows),pairs())["both_correct"],0)
    def test_exact_prior_passage_disjoint(self):
        self.assertEqual(audit()["exact_prior_passage_overlap"],0)

if __name__=="__main__":
    unittest.main()

import unittest
from academy_context_pair_training import pair_metrics
from academy_context_pairs import pairs,audit
from academy_content_ranker import prompt

class ContextPairTests(unittest.TestCase):
    def test_inventory(self):
        a=audit()
        self.assertEqual([a[s]["pairs"] for s in ("train","validation","test")],[22,6,12])
    def test_identical_without_context(self):
        for split in ("train","validation","test"):
            for p in pairs(split):
                a,b=p["tasks"]
                for o in a["options"]:
                    self.assertEqual(prompt(a,o,ablate=True),prompt(b,o,ablate=True))
                    self.assertNotEqual(prompt(a,o),prompt(b,o))
    def test_constant_prediction_cannot_pass_pair(self):
        ps=pairs("test")
        rows=[dict(id=t["id"],answer=0,correct=t["correct"]==0) for p in ps for t in p["tasks"]]
        self.assertEqual(pair_metrics(dict(rows=rows),ps)["both_correct"],0)
        self.assertEqual(pair_metrics(dict(rows=rows),ps)["answer_changed"],0)
    def test_both_answers_required(self):
        ps=pairs("test")
        rows=[dict(id=t["id"],answer=t["correct"],correct=True) for p in ps for t in p["tasks"]]
        self.assertEqual(pair_metrics(dict(rows=rows),ps)["both_correct"],12)
        rows[0].update(answer=None,correct=False)
        self.assertEqual(pair_metrics(dict(rows=rows),ps)["both_correct"],11)

if __name__=="__main__":
    unittest.main()

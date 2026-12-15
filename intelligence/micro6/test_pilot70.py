import unittest
from pilot70 import HERE, TRAIN, json


class Pilot(unittest.TestCase):
    def test_question_pairs(self):
        held = json.loads((HERE/"held67.json").read_text())
        self.assertFalse(set(held) & TRAIN.keys())
        questions = [q for i,y,n in TRAIN.values() for q in (y,n)]
        self.assertEqual(len(set(questions)),16)
        self.assertTrue(all(q.endswith("?") for q in questions))

    def test_inventory(self):
        report = json.loads((HERE/"overlap70.json").read_text())
        for row in [*report["banks"].values(), report["total"]]:
            self.assertEqual(row["raw"], sum(row.get(k,0) for k in
                ("remaining","same","other","partial_same","partial_other")))
        self.assertEqual(sum(r["remaining"] for r in report["banks"].values()),
                         report["total"]["remaining"])
        self.assertFalse(report["training"])

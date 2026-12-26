import unittest
from collections import Counter
from norwegian_meaning_curriculum import build, grade

class MeaningCurriculumTests(unittest.TestCase):
    def test_inventory(self):
        bank=build()
        rows=bank["cases"]
        self.assertEqual(len(rows),68)
        self.assertEqual(len({r["id"] for r in rows}),68)
        self.assertEqual(len({r["original"].casefold() for r in rows}),68)
        self.assertEqual(len(bank["categories"]),34)
        self.assertEqual(set(bank["categories"].values()),{2})
        self.assertEqual(Counter(r["correct"] for r in rows),{0:34,1:34})
        for category in bank["categories"]:
            self.assertEqual({r["correct"] for r in rows if r["category"]==category},{0,1})
        for r in rows:
            self.assertEqual(len(set(r["options"])),2)
            self.assertIs(r["training_approved"],False)
        self.assertIs(bank["training_authorized"],False)
        self.assertIs(bank["independent_evaluation"],False)

    def test_grading(self):
        rows=build()["cases"]
        correct={r["id"]:r["correct"] for r in rows}
        self.assertEqual(grade(correct)["correct"],68)
        self.assertEqual(grade({k:1-v for k,v in correct.items()})["correct"],0)
        self.assertEqual(grade({})["answered"],0)
        self.assertIs(grade(correct)["independent_evaluation"],False)

    def test_invalid_responses(self):
        key=build()["cases"][0]["id"]
        for value in (True,False,-1,2,"0",None):
            with self.assertRaises(ValueError):
                grade({key:value})
        with self.assertRaises(ValueError):
            grade({"unknown":0})

if __name__=="__main__":
    unittest.main()

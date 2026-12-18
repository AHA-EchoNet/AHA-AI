import unittest
from collections import Counter
from academy_reasoning_data import tasks,variants,audit

class ReasoningDataTests(unittest.TestCase):
    def test_inventory(self):
        a=audit()
        self.assertEqual(a["train"]["tasks"],60)
        self.assertEqual(a["validation"]["tasks"],16)
        self.assertEqual(a["test"]["tasks"],24)
    def test_permutation_balance(self):
        for split in ("train","validation","test"):
            for t in tasks(split):
                counts=Counter(y for _,y in variants(t))
                self.assertEqual(len(set(counts.values())),1)
                self.assertEqual(len(counts),len(t["options"]))
    def test_unique_prompt_per_split(self):
        sets=[{p for t in tasks(s) for p,_ in variants(t)} for s in ("train","validation","test")]
        self.assertFalse(sets[0]&sets[1] or sets[0]&sets[2] or sets[1]&sets[2])

if __name__=="__main__":
    unittest.main()

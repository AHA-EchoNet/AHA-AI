import unittest
from academy_semantic_training import run
from academy_semantic_curriculum import pairs,audit,strip_support,BANK
from academy_content_ranker import prompt

class SemanticCurriculumTests(unittest.TestCase):
    def test_inventory(self):
        a=audit()
        self.assertEqual([a[s]["lexemes"] for s in ("train","validation","test")],[12,4,6])
        self.assertEqual([a[s]["pairs"] for s in ("train","validation","test")],[36,12,18])
    def test_disjoint_lexemes(self):
        a,b,c=({x[0] for x in BANK[s]} for s in ("train","validation","test"))
        self.assertFalse(a&b or a&c or b&c)
    def test_query_control(self):
        for p in pairs("test"):
            a,b=p["tasks"]
            for o in a["options"]:
                self.assertEqual(prompt(a,o,ablate=True),prompt(b,o,ablate=True))
                self.assertNotEqual(prompt(a,o),prompt(b,o))
    def test_support_removal_preserves_task(self):
        full=pairs("test")
        removed=strip_support(full)
        for p,q in zip(full,removed):
            for a,b in zip(p["tasks"],q["tasks"]):
                self.assertNotEqual(a["question"],b["question"])
                self.assertTrue(a["question"].endswith(b["question"]))
                self.assertEqual({k:v for k,v in a.items() if k!="question"},
                                 {k:v for k,v in b.items() if k!="question"})
    def test_no_support_and_query_duplicate(self):
        audit()
        for split in BANK:
            for word,a,b,aa,bb in BANK[split]:
                self.assertNotIn(aa[0],aa[1:]+bb[1:])
                self.assertNotIn(bb[0],aa[1:]+bb[1:])

if __name__=="__main__":
    unittest.main()

import unittest
from academy_scale_training import diagnostic
from academy_scale_data import pairs,flatten,audit,TEMPLATES
from academy_content_ranker import prompt

class ScaleCurriculumTests(unittest.TestCase):
    def test_inventory(self):
        a=audit()
        self.assertEqual([a[s]["pairs"] for s in ("train","validation","test")],[384,48,48])
        self.assertEqual([a[s]["tasks"] for s in ("train","validation","test")],[768,96,96])
        self.assertEqual(len(a["train"]["skills"]),6)
    def test_template_separation(self):
        a,b,c=(set(TEMPLATES[s]) for s in ("train","validation","test"))
        self.assertFalse(a&b or a&c or b&c)
    def test_label_balance(self):
        for split in TEMPLATES:
            ts=flatten(pairs(split))
            self.assertEqual(sum(t["correct"]==0 for t in ts),len(ts)//2)
    def test_ablation_identical(self):
        for p in pairs("test"):
            a,b=p["tasks"]
            for o in a["options"]:
                self.assertEqual(prompt(a,o,ablate=True),prompt(b,o,ablate=True))
                self.assertNotEqual(prompt(a,o),prompt(b,o))
    def test_small_subset(self):
        self.assertEqual(len([p for p in pairs("train") if p["template"]==0]),96)

if __name__=="__main__":
    unittest.main()

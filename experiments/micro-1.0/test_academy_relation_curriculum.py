import unittest
from academy_relation_training import rule_report
from academy_relation_curriculum import proof,pairs,flatten,audit,symbolic
from academy_content_ranker import prompt

class RelationCurriculumTests(unittest.TestCase):
    def test_inventory_and_keys(self):
        a=audit()
        self.assertEqual([a[s]["pairs"] for s in ("train","validation","test")],[72,24,36])
        self.assertEqual([a[s]["concepts"] for s in ("train","validation","test")],[48,16,24])
    def test_equivalence_symmetric_transitive(self):
        self.assertEqual(proof([("equivalent","a","b"),("equivalent","b","c")],
                               ("equivalent","c","a")),[1,0])
    def test_opposition_symmetric_not_transitive(self):
        facts=[("opposite","a","b"),("opposite","b","c")]
        self.assertEqual(proof(facts,("opposite","b","a")),[0])
        self.assertIsNone(proof(facts,("opposite","a","c")))
    def test_direction_and_relation_boundary(self):
        facts=[("subtype","a","b"),("subtype","b","c"),("related","c","d")]
        self.assertEqual(proof(facts,("subtype","a","c")),[0,1])
        self.assertIsNone(proof(facts,("subtype","c","a")))
        self.assertIsNone(proof(facts,("subtype","a","d")))
    def test_no_premise_shortcut(self):
        for p in pairs("test"):
            a,b=p["tasks"]
            for o in a["options"]:
                self.assertEqual(prompt(a,o,ablate=True),prompt(b,o,ablate=True))
                self.assertNotEqual(prompt(a,o),prompt(b,o))
    def test_rule_reference(self):
        r=rule_report(pairs("test"))
        self.assertEqual(r["correct"],72)
        self.assertEqual(r["pairs"]["both_correct"],36)
        self.assertEqual(sum(x["evidence_indices"] is not None for x in r["rows"]),36)
    def test_reject_unknown_relations(self):
        with self.assertRaises(ValueError):
            proof([("unknown","a","b")],("subtype","a","b"))

if __name__=="__main__":
    unittest.main()

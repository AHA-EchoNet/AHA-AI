import unittest
from collections import Counter
import torch
from statement_stance import cases,encode,aggregate,tensorize,Reader,NAMES,VALUES,PATTERNS,SCENARIOS

class StanceTests(unittest.TestCase):
    def test_split_inventory(self):
        for split,n in (("train",1920),("validation",480),("test",480)):
            rows=list(cases(split))
            self.assertEqual(len(rows),n)
            self.assertEqual(len({(r.group,r.variant,r.kind) for r in rows}),n)
            self.assertEqual(set(Counter(r.kind for r in rows).values()),{n//len(SCENARIOS)})
        for data in (NAMES,VALUES,PATTERNS):
            self.assertFalse(set(data["train"])&set(data["test"]))

    def test_oracle_semantics_and_exact_evidence(self):
        for row in cases("test"):
            _,_,spans=encode(row.source,row.question)
            result=aggregate(row.source,spans,row.labels)
            self.assertEqual(result["status"],row.expected)
            self.assertFalse(result["truth_verified"])
            for e in result["evidence"]:
                self.assertEqual(e["quote"],row.source[slice(*e["span"])])

    def test_no_implicit_correction_or_negation(self):
        text="A. B."
        spans=[(0,2),(3,5)]
        for labels,expected in [((1,2),"conflict"),((2,1),"conflict"),
                ((1,3),"supported"),((1,5),"refuted"),((2,4),"supported"),
                ((0,3),"unknown"),((4,2),"conflict")]:
            self.assertEqual(aggregate(text,spans,labels)["status"],expected)
        self.assertEqual(aggregate("",[],[])["status"],"unknown")

    def test_invalid_offsets_and_query(self):
        with self.assertRaises(ValueError):
            aggregate("ABC",[(0,2),(1,3)],[1,2])
        with self.assertRaises(ValueError):
            aggregate("ABC",[(0,3)],[99])
        with self.assertRaises(ValueError):
            encode("Test.","Hva er alt?")

    def test_finite_model_output(self):
        model=Reader().eval()
        x,l,y=tensorize(list(cases("test"))[:4])
        with torch.no_grad():
            scores=model(x,l)
        self.assertEqual(tuple(scores.shape),(4,2,6))
        self.assertTrue(torch.isfinite(scores).all())

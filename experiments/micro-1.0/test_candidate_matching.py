import unittest
from collections import defaultdict
import torch
from candidate_matching import cases,NAMES,pack,tensorize,Matcher,choose

class CandidateMatchingTests(unittest.TestCase):
    def test_split_inventory_and_unseen_names(self):
        for split,n in (("train",960),("validation",240),("test",240)):
            rows=list(cases(split))
            self.assertEqual(len(rows),n)
            self.assertTrue(all(r.entity in NAMES[split] for r in rows))
        self.assertFalse(set(NAMES["train"])&set(NAMES["test"]))

    def test_contrasts_and_grounded_surfaces(self):
        pairs=defaultdict(list)
        for row in cases("test"):
            pack(row)
            pairs[row.group,row.kind].append(row)
        for (_,kind),rows in pairs.items():
            self.assertEqual(len(rows),2)
            self.assertEqual(rows[0].entity,rows[1].entity)
            self.assertEqual(rows[0].field,rows[1].field)
            self.assertEqual({r.answer for r in rows},{"oker","safir"} if kind in ("first","second") else {"ukjent"})

    def test_fail_closed_selection(self):
        self.assertEqual(choose((),()),"ukjent")
        self.assertEqual(choose(("oker","safir"),(.7,.2)),"oker")
        self.assertEqual(choose(("oker","safir"),(.2,.8)),"safir")
        self.assertEqual(choose(("oker","safir"),(.7,.8)),"ukjent")
        self.assertEqual(choose(("oker","safir"),(.2,.1)),"ukjent")

    def test_model_shape_and_candidate_order_equivariance(self):
        model=Matcher().eval()
        q,x,y=tensorize(list(cases("test"))[:5])
        with torch.no_grad():
            result=model(q,x)
            self.assertEqual(tuple(result.shape),(5,2))
            self.assertTrue(torch.isfinite(result).all())
            self.assertTrue(torch.allclose(model(q,x.flip(1)),result.flip(1),atol=1e-6))

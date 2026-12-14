import unittest
from two_stage.run import bank,TIMES,metrics,positions,splits,NAMES


class TwoStage(unittest.TestCase):
    def test_contrasts(self):
        for t in TIMES:
            rows=list(bank(t))
            self.assertEqual(len(rows),2048)
            for i in range(0,len(rows),4):
                a,b,c,d=rows[i:i+4]
                self.assertEqual([r[2] for r in (a,b,c,d)],[0,1,2,2])
                self.assertEqual([("av","hos")],[(x,y) for x,y in zip(b[0],c[0]) if x!=y])
                self.assertEqual(a[0][positions(a[0])[2]],b[0][positions(b[0])[3]])
                self.assertEqual(d[0][d[1]+1:d[1]+4],["i","nærheten","av"])

    def test_disjoint(self):
        self.assertEqual(len({tuple(w) for t in TIMES for w,j,k in bank(t)}),6144)
        for w,j,k in splits()[0]:
            self.assertFalse(set(w)&set(NAMES))

    def test_counts(self):
        self.assertEqual(metrics([[0,1,2,2],[1,2,0,1]]),[5,2,2,1,1,1])

    def test_gate(self):
        try:
            import torch
        except ImportError:
            self.skipTest("torch in CI")
        from two_stage.run import scores
        z=torch.eye(2)
        out=scores(z,[torch.tensor([[1.,0.,0.],[0.,1.,0.]]),z,z.flip(1)])
        self.assertTrue(torch.equal(out["gate"][0],out["split"][0]))
        self.assertTrue(torch.equal(out["gate"][1],out["joint"][1]))
        self.assertFalse(torch.equal(out["gate"][1],out["split"][1]))

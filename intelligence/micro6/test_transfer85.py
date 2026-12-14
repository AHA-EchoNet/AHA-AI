import unittest
from prose85 import TRAINING,FRESH,rows
from passages84 import hand


class Prose(unittest.TestCase):
    def test_polarity(self):
        for groups in (TRAINING,FRESH):
            data = list(rows(groups))
            self.assertEqual(len(set(data)),len(groups)*6)
            for (a,t,y),(b,u,z) in zip(data[::2],data[1::2]):
                self.assertEqual(a,b.replace(" ikke",""))
                self.assertEqual(t,u)
                self.assertIn((y,z),[(0,1),(1,0),(2,2)])

    def test_holdout(self):
        test = {r[1] for r in rows(FRESH)}
        self.assertEqual(len(test),18)
        self.assertTrue(test.isdisjoint(r[1] for r in rows(TRAINING)))
        self.assertTrue(test.isdisjoint(r[1] for r in hand()))
        self.assertTrue({r[1] for r in TRAINING}.isdisjoint(r[1] for r in FRESH))

    def test_audit_groups(self):
        try:
            import numpy as np
            import scipy
        except ImportError:
            self.skipTest("NumPy and SciPy required")
        from audit85 import topics,predict
        groups = topics()
        self.assertEqual(len(groups),20)
        for i,test in enumerate(groups):
            train = sum(groups[:i]+groups[i+1:],[])
            for field in (0,1):
                self.assertTrue({r[field] for r in train}.isdisjoint(r[field] for r in test))
            self.assertEqual(sorted(r[2] for r in test),[0,0,1,1,2,2])
        for key in ("joint","length","excerpt","claim"):
            pred = predict(train,test,key)
            blinded = [(a,b,99) for a,b,y in test]
            np.testing.assert_array_equal(pred,predict(train,blinded,key))

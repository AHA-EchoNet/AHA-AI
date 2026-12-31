import unittest
try:
    import numpy as np
    import scipy
except ImportError:
    raise unittest.SkipTest("NumPy and SciPy required")
from adapt84 import pool, classify, gradient, hand, bank, TRAIN, FORMS, EXTRA


class Adapt(unittest.TestCase):
    def check_gradient(self,param,d,f):
        for i in np.ndindex(param.shape):
            old = param[i]
            param[i] = old+1e-5
            plus = f()
            param[i] = old-1e-5
            minus = f()
            param[i] = old
            self.assertAlmostEqual(d[i],(plus-minus)/2e-5,places=6)

    def test_pool(self):
        rng = np.random.default_rng(84)
        raw = rng.normal(size=(9,4))
        delta = rng.normal(size=4)
        offsets = np.array([0,2,3,9])
        d = rng.normal(size=(3,4))
        h,back = pool(raw,offsets,delta)
        self.check_gradient(delta,back(d),lambda:(pool(raw,offsets,delta)[0]*d).sum())

    def test_joint(self):
        rng = np.random.default_rng(85)
        a,b = rng.normal(size=(2,6,4))
        params = [rng.normal(size=(4,3)),rng.normal(size=(4,3)),rng.normal(size=3)]
        y = np.arange(6)%3
        def run():
            return classify(a,b,params,y,2.)
        loss,grads,da,db = run()
        for p,d in zip(params+[a,b],list(grads)+[da,db]):
            self.check_gradient(p,d,lambda:run()[0])
        expected = gradient(a,b,y,params,0)
        for grad,ref in zip(classify(a,b,params,y)[1],expected[1]):
            np.testing.assert_allclose(grad,ref)

    def test_manual(self):
        rows = list(hand())
        self.assertEqual(len(set(rows)),36)
        self.assertEqual(len({s for _,s,_ in rows}),18)
        self.assertTrue(set(r[1] for r in rows).isdisjoint(
            r[1] for r in bank(TRAIN,FORMS+EXTRA)))
        self.assertEqual(np.bincount([r[2] for r in rows]).tolist(),[12,12,12])

import unittest
try:
    import numpy as np
    import scipy
except ImportError:
    raise unittest.SkipTest("NumPy and SciPy required")
from contrast83 import gradient, TRAIN, TOPICS, HELD, FORMS, EXTRA, bank, fit_pair


class Contrast(unittest.TestCase):
    def test_gradient(self):
        rng = np.random.default_rng(83)
        a,b = rng.normal(size=(2,6,3))
        params = [rng.normal(size=(3,4)),rng.normal(size=(3,4)),rng.normal(size=4)]
        def run():
            return gradient(a,b,np.arange(6)%3,params,1)
        for param,d in zip(params,run()[1]):
            for i in np.ndindex(d.shape):
                old = param[i]
                param[i] = old+1e-5
                plus = run()[0]
                param[i] = old-1e-5
                minus = run()[0]
                param[i] = old
                self.assertAlmostEqual(d[i],(plus-minus)/2e-5,places=6)

    def test_split(self):
        self.assertTrue(set(sum(HELD,())).isdisjoint(sum(FORMS+EXTRA,())))
        self.assertTrue(set(" ".join(TOPICS).split()).isdisjoint(" ".join(TRAIN).split()))
        self.assertEqual(len(set(bank(TOPICS,HELD))),144)

    def test_single_prediction(self):
        a,b = np.random.default_rng(83).normal(size=(2,9,3))
        y = np.arange(9)%3
        self.assertEqual(fit_pair(a,b,y,8,1).shape,(1,))

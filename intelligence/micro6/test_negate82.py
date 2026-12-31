import unittest
try:
    import numpy as np
    import scipy
except ImportError:
    raise unittest.SkipTest("NumPy and SciPy required")
from negate82 import step, train, bank, TRAIN, TEST, FORMS, EXTRA, NEW


class Negations(unittest.TestCase):
    def test_gradient(self):
        rng = np.random.default_rng(42)
        a,b = rng.normal(size=(2,6,4))
        y = np.arange(6)%3
        g = rng.normal(size=4)
        W = rng.normal(size=(12,3))
        _,dg,dW = step(a,b,y,g,W)
        for param,grad in ((g,dg),(W,dW)):
            for i in np.ndindex(param.shape):
                old = param[i]
                param[i] = old+1e-5
                plus = step(a,b,y,g,W)[0]
                param[i] = old-1e-5
                minus = step(a,b,y,g,W)[0]
                param[i] = old
                self.assertAlmostEqual((plus-minus)/2e-5,grad[i],places=6)

    def test_partition(self):
        data = set(bank(TRAIN,FORMS+EXTRA))
        self.assertEqual(len(data),576)
        self.assertTrue(data.isdisjoint(bank(TEST,NEW)))
        self.assertTrue(set(sum(FORMS+EXTRA,())).isdisjoint(sum(NEW,())))

    def test_frozen(self):
        x = np.eye(3)
        g = np.ones(3)
        result,_ = train(x,x,np.arange(3),g,False)
        np.testing.assert_array_equal(g,result)

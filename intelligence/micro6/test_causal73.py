import unittest
try:
    import numpy as np
except ImportError:
    raise unittest.SkipTest("NumPy required for probe")
from causal73 import TRAIN, TEST, rows, measure, fit


class CausalTests(unittest.TestCase):
    def test_split(self):
        self.assertTrue(set(TRAIN).isdisjoint(TEST))
        for words in (TRAIN, TEST):
            data = list(rows(words))
            self.assertEqual(len(set(data)),8*len(words))
            for a,b in zip(data[::2],data[1::2]):
                self.assertEqual(a[1],b[1])
                self.assertNotEqual(a[0],b[0])
                self.assertNotEqual(a[2],b[2])

    def test_metrics(self):
        y = np.array([True,False,False,True])
        self.assertEqual(measure(y,y)["complete"],1)
        self.assertEqual(measure(~y,y)["both"],0)
        self.assertEqual(measure(np.ones_like(y),y),
                         dict(correct=2,yes=4,flips=0,both=0,complete=0))

    def test_probe(self):
        X = np.array([[1.,0],[-1.,0]])
        predict = fit(X,np.array([True,False]))
        np.testing.assert_array_equal(predict(-X),[False,True])

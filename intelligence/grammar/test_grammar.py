import unittest
from grammar.run import *


class Grammar(unittest.TestCase):
    def test_swap(self):
        self.assertEqual(metrics([1]*16),[4]*6)
        self.assertEqual(metrics([1]*4+[0]*12),[2,2,0,0,0,0])

    def test_split(self):
        val={t for b in validation() for t,y in b}
        final={t for b in tests()[:3]+[exam(NEW),exam(VERBS[:4])] for t,y in b}
        self.assertEqual(len(final),2528)
        self.assertFalse(val&final)
        for seed in (42,43,44):
            for i,(a,b) in enumerate(zip(training(seed,False),training(seed,True),strict=True)):
                if i<100:
                    self.assertEqual(a,b)
                self.assertFalse((val|final).intersection(t for t,y in a+b))
                self.assertEqual(a[8:],b[8:])
                self.assertEqual(sum(y for t,y in b),8)

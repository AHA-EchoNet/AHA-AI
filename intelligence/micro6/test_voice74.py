import unittest
try:
    import numpy as np
except ImportError:
    raise unittest.SkipTest("NumPy required")

from voice74 import bank, metrics, TRAIN, TEST


class VoiceTests(unittest.TestCase):
    def test_meaning(self):
        for novel in (False,True):
            for a,b,y in bank(TEST,novel):
                s,q = a.lower().split(". ")
                t,r = b.lower().split(". ")
                self.assertEqual(q,r)
                x,_,z = s.split()
                self.assertEqual(t.split()[::4],[z,x])
                self.assertEqual(y,q==f"førte {x} til {z}?")

    def test_balance(self):
        for words in (TRAIN,TEST):
            data = list(bank(words))
            self.assertEqual(len(set(data)),8*len(words))
            self.assertEqual(sum(y for _,_,y in data),4*len(words))

    def test_wrong_agreement(self):
        y = np.array([True,False,False,True])
        bad = metrics(np.array([~y,~y]),y)
        self.assertEqual((bad["agree"],bad["both"]),(4,0))
        self.assertEqual(metrics(np.array([y,y]),y)["all_eight"],1)

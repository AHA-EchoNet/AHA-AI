import unittest
try:
    import numpy as np
except ImportError:
    raise unittest.SkipTest("NumPy required")
from verify81 import TRAIN, TEST, FORMS, NEW, bank, measure


class Verification(unittest.TestCase):
    def test_contrasts(self):
        seen = set()
        for topics,forms,n in [(TRAIN,FORMS,288),(TEST,FORMS,96),(TEST,NEW,48)]:
            data = list(bank(topics,forms))
            self.assertEqual(len(data),n)
            for (a,s,y),(b,t,z) in zip(data[::2],data[1::2]):
                self.assertEqual(a,b.replace(" ikke",""))
                self.assertEqual(s,t)
                self.assertIn((y,z),[(0,1),(1,0),(2,2)])
                self.assertNotIn((a,s),seen)
                seen.add((a,s))

    def test_ambiguity(self):
        y = np.array([0,1,2,2])
        m = measure(y,np.array([0,0,2,2]))
        self.assertEqual((m["pairs"],m["decisive_pairs"]),(1,0))
        self.assertEqual(measure(y,y)["decisive_pairs"],1)

    def test_temporal(self):
        for _,s,y in bank(TEST,NEW):
            if "inntraff etter" in s:
                self.assertEqual(y,2)

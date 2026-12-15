import unittest
from collections import Counter
try:
    import numpy as np
except ImportError:
    raise unittest.SkipTest("NumPy required")
from source80 import TRAIN, TEST, FORMS, NOVEL, bank, compare


class Sources(unittest.TestCase):
    def test_partition(self):
        self.assertTrue(set(" ".join(TRAIN).split()).isdisjoint(" ".join(TEST).split()))
        self.assertTrue(set(sum(FORMS,[])).isdisjoint(sum(NOVEL,[])))

    def test_balance(self):
        seen = set()
        for topics,forms,n in [(TRAIN,FORMS,48),(TEST,FORMS,16),(TEST,NOVEL,8)]:
            data = list(bank(topics,forms))
            self.assertEqual(Counter(y for s,y in data),dict.fromkeys(range(5),n))
            for s,_ in data:
                self.assertNotIn(s,seen)
                seen.add(s)

    def test_test_labels_do_not_fit(self):
        x = np.tile(np.eye(5),(3,1))
        y = np.tile(np.arange(5),3)
        y[10:] = (y[10:]+1)%5
        result = compare(x,y,5,5)
        self.assertEqual(result["topics"]["correct"],5)
        self.assertEqual(result["both"]["correct"],0)

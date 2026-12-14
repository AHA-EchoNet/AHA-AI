import unittest
from selection.run import validation,final,select,batches


class Selection(unittest.TestCase):
    def test_split(self):
        v,f=({t for bank in banks for t,y in bank} for banks in (validation(),final()))
        self.assertEqual((len(v),len(f)),(640,1504))
        self.assertFalse(v&f)
        for seed in (42,43,44):
            for batch in batches(seed,True):
                self.assertFalse((v|f).intersection(t for t,y in batch))

    def test_limit(self):
        self.assertEqual(select({0:[90]*4,50:[81,90,90,150],100:[82,90,90,95]}),100)

    def test_fallback(self):
        self.assertEqual(select({0:[90]*4,50:[90]*4,100:[92,92,92,89]}),0)

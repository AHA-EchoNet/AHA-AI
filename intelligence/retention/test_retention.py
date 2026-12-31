import unittest
from retention.run import batches,tests,passes


class Retention(unittest.TestCase):
    def test_disjoint(self):
        held={t for bank in tests() for t,_ in bank}
        self.assertEqual(len(held),1504)
        for seed in (42,43,44):
            for mix in (True,False):
                for batch in batches(seed,mix):
                    self.assertFalse(held.intersection(t for t,_ in batch))

    def test_budget(self):
        for mix in (True,False):
            rows=list(batches(42,mix))
            self.assertEqual(len(rows),200)
            for batch in rows:
                self.assertEqual((len(batch),sum(y for _,y in batch)),(16,8))

    def test_limits(self):
        base=[80,120,90,512]
        self.assertTrue(passes(base,[72,112,82,564]))
        self.assertFalse(passes(base,[72,111,82,600]))
        self.assertFalse(passes(base,[80,120,90,563]))

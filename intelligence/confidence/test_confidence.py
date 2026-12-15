from confidence.run import splits
import unittest


class Confidence(unittest.TestCase):
    def test_overlap(self):
        banks=splits()
        self.assertEqual(list(map(len,banks)),[2048,1024,1024,1024])
        self.assertEqual(len({tuple(w) for bank in banks for w,i,y in bank}),5120)

    def test_balance(self):
        for bank in splits():
            self.assertEqual(sum(y==2 for w,i,y in bank),len(bank)//2)
            self.assertTrue(all(0<i<len(w)-1 for w,i,y in bank))

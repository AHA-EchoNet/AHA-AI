import unittest
from names.run import TRAIN, TEST, split, bank


class Names(unittest.TestCase):
    def test_names(self):
        self.assertEqual(len(set(TRAIN+TEST)),64)

    def test_matching(self):
        a,b = split(len)
        self.assertEqual(sorted(sum(a,())),sorted(sum(b,())))
        self.assertTrue(all(len(x)==len(y) for x,y in a))
        self.assertTrue(all(len(x)!=len(y) for x,y in b))

    def test_balance(self):
        ps = [("Eva","Jan")]
        for flag in (True,False):
            items = list(bank(ps,flag))
            self.assertEqual(sum(y for _,_,y in items)*2,len(items))
            self.assertEqual(len(set(items)),len(items))

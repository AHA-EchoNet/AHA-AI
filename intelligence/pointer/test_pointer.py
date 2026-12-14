import unittest
from pointer.run import *


class Pointer(unittest.TestCase):
    def test_names(self):
        self.assertFalse(set(TRAIN)&set(TEST))
        for kind,p,opts,first,d in examples(False):
            w=p.split()
            self.assertNotIn(d,w)
            self.assertEqual(min(opts,key=w.index),first)
            self.assertEqual(sum(t in TEST for t in w),2 if kind=="two" else 3)

    def test_pairs(self):
        for k in ("two","front","inside","end"):
            rows=[r for r in examples(False) if r[0]==k]
            self.assertEqual(len(rows),256)
            for a,b in zip(rows[::2],rows[1::2]):
                self.assertEqual(a[2],b[2])
                self.assertNotEqual(a[3],b[3])

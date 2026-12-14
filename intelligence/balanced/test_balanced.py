import unittest
from balanced.run import *


class Balanced(unittest.TestCase):
    def test_budget(self):
        for k in ("old","equal","varied"):
            data=list(training(k))
            self.assertEqual((len(data),sum(l for _,l in data)),(512,256))
            if k!="old":
                self.assertEqual({len(w) for w,_ in data},{7})

    def test_holdout(self):
        self.assertFalse(set(TRAIN)&set(TEST))
        self.assertFalse(set(sum(TRAIN_VERBS,()))&set(sum(HELD,())))
        data=list(exam())
        self.assertEqual(len(data),4096)
        for w,k,src in data:
            self.assertEqual(len(w),6+2*(k%4==3)+2*src)

    def test_threshold(self):
        self.assertTrue(gate(.75,.75))
        self.assertFalse(gate(1,.74))

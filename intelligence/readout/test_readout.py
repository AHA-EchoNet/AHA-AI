import unittest
from readout.run import training,rule
from names.run import TRAIN,TEST


class Readout(unittest.TestCase):
    def test_names(self):
        self.assertFalse(set(TRAIN)&set(TEST))
        self.assertEqual(len(training()),1024)

    def test_rule(self):
        for r in training():
            self.assertEqual(rule(r),r[-1])

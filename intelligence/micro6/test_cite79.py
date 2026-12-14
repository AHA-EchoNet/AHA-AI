import unittest
try:
    import numpy
except ImportError:
    raise unittest.SkipTest("NumPy required")
from cite79 import TRAIN, TEST, cases, combine, answer, evaluate, align


class Citation(unittest.TestCase):
    def test_labels(self):
        self.assertTrue(set(TRAIN).isdisjoint(TEST))
        rows = list(cases(TEST,True))
        self.assertEqual(len(rows),64)
        for lines,x,y,label,ids in rows:
            self.assertEqual(answer(lines,x,y),(label,ids))

    def test_conflict(self):
        self.assertEqual(combine([2,1,0,2]),("conflict",[1,2]))
        self.assertEqual(combine([2,2]),("unknown",[]))

    def test_direction(self):
        self.assertEqual(align("Flommen ble utløst av regnet.","regnet","flommen")[1],-1)
        self.assertEqual(align("Regnet skapte flommen.","regnet","flommen")[1],1)

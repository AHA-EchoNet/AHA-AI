import unittest
from whole.run import training,novel,shifted,bag


class Whole(unittest.TestCase):
    def test_shift(self):
        for row in training():
            k,t,p,q,o,g=shifted(novel(row))
            words=p.rstrip(".").split()
            if t=="present":
                self.assertIn(o[g],words)
                self.assertNotIn(o[1-g],words)
            else:
                self.assertEqual(words[{"first":3,"last":4,"middle":2}[t]],o[g])

    def test_bag(self):
        for row in training():
            self.assertEqual(bag(row),bag(shifted(row)))

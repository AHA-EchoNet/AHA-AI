import unittest
from relative.run import train_rows,place,position,training


class Relative(unittest.TestCase):
    def test_holdout(self):
        for mix in (True,False):
            rows=list(train_rows(mix))
            self.assertEqual(len(rows),768)
            self.assertEqual(sum(r[2].startswith("svært") for r in rows),384 if mix else 0)
            self.assertTrue(all(len(r[2].split())==5 for r in rows))

    def test_position(self):
        for r in training():
            if r[1]!="middle":
                for f in range(4):
                    self.assertEqual(position(place(r,f),True),r[-1])

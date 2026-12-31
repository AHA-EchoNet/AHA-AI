from uncertainty.run import *
import unittest
from collections import Counter


class Unknown(unittest.TestCase):
    def test_balance(self):
        for train in (False,True):
            rows=list(cases(train))
            self.assertEqual(len(rows),2048)
            self.assertEqual(set(Counter((r[-1],r[2]==2) for r in rows).values()),{512})
            for words,i,k,x,y,src in rows:
                self.assertEqual(len(words),7+2*src)
                self.assertEqual(src,"ifølge" in words)
                self.assertEqual(decode([w for w in words if w in (TRAIN if train else TEST)],k),(x,y))

    def test_split(self):
        a,b=[{tuple(r[0]) for r in cases(t)} for t in (True,False)]
        self.assertEqual(len(a|b),4096)

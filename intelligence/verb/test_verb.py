import unittest
from verb.run import *


class Verb(unittest.TestCase):
    def test_roles(self):
        for train in (True,False):
            names=TRAIN if train else TEST
            for words,i,k,x,y,_ in cases(train):
                self.assertEqual(len(words),7)
                self.assertTrue(0<i<6)
                self.assertEqual(decode([w for w in words if w in names],k),(x,y))

    def test_split(self):
        a,b=[{tuple(r[0]) for r in cases(t)} for t in (True,False)]
        self.assertEqual((len(a),len(b),len(a&b)),(1536,2304,0))

    def test_unknown(self):
        self.assertEqual(decode(["Liv","Jan"],2),("ukjent","Liv"))

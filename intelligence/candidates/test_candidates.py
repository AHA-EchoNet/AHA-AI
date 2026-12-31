import unittest
from candidates.run import *


class Candidates(unittest.TestCase):
    def test_source(self):
        self.assertEqual(positions("Forrige uke kontaktet Linn Gustav ifølge Mari".split()),[0,4,3,4])
        with self.assertRaises(ValueError):
            positions("Linn sov ifølge Mari".split())

    def test_training(self):
        tr,_,_,old=splits()
        for rows in (tr,varied(tr),timed(tr,True),old):
            for words,j,k in rows:
                self.assertEqual(len(positions(words)),4)
                self.assertFalse(set(PEOPLE)&set(words))

    def test_pairs(self):
        seen=set()
        for bank in [fresh(t) for t in NEW]+[probes(t) for t in TIMES]:
            for group in bank:
                actors=set()
                for words,j,k in group:
                    seen.add(tuple(words))
                    if k!=2:
                        actors.add(words[positions(words)[2+k]])
                    self.assertEqual(words[j+1]=="av",k==1)
                self.assertEqual(len(actors),1)
        self.assertEqual(len(seen),9216)

    def test_features(self):
        try:
            import torch
        except ImportError:
            self.skipTest("torch in CI")
        x=torch.arange(8).reshape(1,8)
        for mode,expected in (("window",[0,1,2,3]),("edges",[0,1,2,3,4,5]),("names",[0,1,2,3,6,7])):
            self.assertEqual(select(x,mode).tolist(),[expected])

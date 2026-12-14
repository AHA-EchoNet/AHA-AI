import unittest
from answer_rate.run import family,choose,quota,splits,NAMES


class Rate(unittest.TestCase):
    def test_unique(self):
        banks=splits()+[list(family(i)) for i in range(2)]
        self.assertEqual(len({tuple(w) for b in banks for w,j,k in b}),7168)

    def test_labels(self):
        for front in (False,True):
            bank=list(family(front))
            self.assertEqual([sum(k==i for w,j,k in bank) for i in range(3)],[256,256,512])
            for w,j,k in bank:
                self.assertEqual(w[j+1]=="av",k==1)
                self.assertEqual(w[j-1]=="ble" or (front and w[j-2]=="ble"),k!=0)
                self.assertIn(len(set(w)&set(NAMES)),(2,3))

    def test_floor(self):
        good=([40,30,5,10,75],100)
        bad=([39,39,0,11,89],100)
        self.assertEqual(choose([(0,[good,good]),(.5,[good,bad])])[0],0)

    def test_budget(self):
        try:
            import torch
        except ImportError:
            self.skipTest("torch in CI")
        self.assertEqual(quota(torch.tensor([0.,1.,1.,1.]),torch.tensor([0,1,0,1])).tolist(),[2,1,0,2])

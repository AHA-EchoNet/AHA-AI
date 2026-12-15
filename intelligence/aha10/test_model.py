import unittest
import random
import numpy as np
from dialogue import VOCAB,make,prompt,choices,CITIES,JOBS,batch
from transformer import Decoder


class TestDecoder(unittest.TestCase):
    def test_gradient(self):
        model = Decoder(9,width=8,layers=2,heads=2,context=8)
        model.p = {k:v.astype(float) for k,v in model.p.items()}
        x = np.array([[1,2,1,4],[2,5,4,6]])
        y = np.array([[-1,1,4,7],[-1,-1,6,0]])
        _,g = model.forward(x,y)
        self.assertEqual(set(g),set(model.p))
        for k,w in model.p.items():
            i = np.unravel_index(abs(g[k]).argmax(),w.shape)
            old = w[i]
            w[i] = old+1e-6
            plus = model.forward(x,y)[0]
            w[i] = old-1e-6
            minus = model.forward(x,y)[0]
            w[i] = old
            self.assertAlmostEqual((plus-minus)/2e-6,g[k][i],places=5,msg=k)

    def test_causal(self):
        model = Decoder(10,width=12,layers=2,heads=3)
        y = np.array([[-1,3,-1,-1]])
        a = model.forward(np.array([[1,2,3,4]]),y)
        b = model.forward(np.array([[1,2,8,9]]),y)
        self.assertEqual(a[0],b[0])
        for k in a[1]:
            np.testing.assert_array_equal(a[1][k],b[1][k])

    def test_disjoint(self):
        for i in range(24):
            for bank in (CITIES,JOBS):
                self.assertFalse(set(choices(i,bank,True))&set(choices(i,bank,False)))

    def test_mask(self):
        X,Y = batch(random.Random(10),12)
        self.assertEqual(X.shape,Y.shape)
        for x,y in zip(X,Y):
            k = np.flatnonzero(y>=0)[0]
            self.assertEqual(VOCAB[x[k]],"<svar>")
            self.assertEqual(VOCAB[y[y>=0][-1]],"<slutt>")

    def test_followup(self):
        from dialogue import turns,IDS
        rng = random.Random(1401)
        for _ in range(300):
            source,q,a = turns(rng,True)
            ids = prompt(source,q,True)
            self.assertLessEqual(len(ids)+len(a.split()),64)
            if q.count("?")==2 and " og yrket" not in q and " og bosted" not in q:
                self.assertEqual(a.split()[0],q.split()[-2])
        ids = prompt("Ada bor i Alta. Mats bor i Oslo.","Hvor bor Ada? Og Mats?",True)
        self.assertEqual(ids[ids.index(IDS["mats"])-1],IDS["<kilde>"])
        self.assertEqual(ids.count(IDS["<kilde>"]),2)

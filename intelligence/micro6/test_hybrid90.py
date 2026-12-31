import unittest
try:
    import numpy as np
    import scipy
except ImportError:
    raise unittest.SkipTest("NumPy and SciPy required")
from hybrid90 import samples,topics,scores,matrix
from challenge91 import challenges
from relevance91 import guard


class Hybrid(unittest.TestCase):
    def test_split(self):
        groups = topics()
        self.assertEqual(len(groups),20)
        for g in groups:
            first = list(samples(g,range(3)))
            last = list(samples(g,[3]))
            self.assertTrue({r[0] for r in first}.isdisjoint(r[0] for r in last))
            self.assertEqual([r[2] for r in last],[0,1,1,0,2,2])

    def test_sparse_kernel(self):
        texts = ["Førte det til stans?", "Ukjent årsak","Andre grunner","Ny tekst"]
        sets = [{s[i:i+3] for i in range(len(s)-2)} for s in map(str.casefold,texts)]
        vocab = sorted(set.union(*sets[:3]))
        X = np.array([[t in row for t in vocab] for row in sets],float)
        X -= X[:3].mean(0)
        X /= np.linalg.norm(X,axis=1,keepdims=True)
        np.testing.assert_allclose(matrix(texts,3),X@X[:3].T,atol=1e-10)

    def test_independent(self):
        train = list(samples(topics()[0],[0]))
        test = list(samples(topics()[1],[3]))
        enc = [lambda s:np.array([len(s),s.count("a")])]
        all_scores = scores(train,test,enc)
        single = scores(train,[(test[0][0],test[0][1],99)],enc)
        for k in single:
            np.testing.assert_allclose(single[k][0],all_scores[k][0],atol=1e-10)

    def test_swaps(self):
        reg,swap,inc,keys = challenges()
        self.assertEqual((len(reg),len(swap),len(inc),len(keys)),(48,48,16,112))
        for (a,b,_),(q,s,y) in zip(reg,swap):
            self.assertEqual(a,q)
            self.assertNotEqual(b,s)
            self.assertEqual(y,2)
        self.assertTrue({r[1] for r in reg}.isdisjoint(
            r[1] for g in topics() for r in samples(g,[0])))

    def test_guard(self):
        for label in range(3):
            self.assertEqual(guard(label,"Andre temaer.","vedtaket","flyttingen"),2)
            self.assertEqual(guard(label,"Vedtaket er omtalt.","vedtaket","flyttingen"),label)

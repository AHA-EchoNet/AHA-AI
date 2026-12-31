import unittest
try:
    import numpy as np
    import scipy
except ImportError:
    raise unittest.SkipTest("NumPy and SciPy required")
from hybrid90 import samples,topics
from normalize93 import normalize,parse,compare
from topics92 import CASES,extra
from independent93 import TOPICS
from challenge91 import FRESH


class Orientation(unittest.TestCase):
    def test_forms(self):
        for t in topics()+CASES+TOPICS+FRESH:
            rows = list(samples(t,range(4)))
            for i,(q,s,y) in enumerate(rows):
                self.assertEqual(parse(q),(*t[1:3],i%2))
                self.assertEqual(normalize((q,s,y))[0],rows[(i%6)//2*2])

    def test_reject(self):
        for q in ("Førte a til a?","Førte regnet kanskje til flommen?",
                  "Var det ikke slik at vinden stilnet?","Skyldtes skaden regnet? Nei."):
            self.assertRaises(ValueError,parse,q)

    def test_distinct(self):
        data = topics()+CASES+TOPICS+FRESH
        self.assertEqual(len(set(t[1:3] for t in data)),44)
        self.assertEqual(len(set(r[1] for t in data for r in samples(t,[0]))),132)
        self.assertEqual(len(set(r for t in topics() for r in samples(extra(t),range(3)))),360)

    def test_blind(self):
        train = list(samples(topics()[0],[0]))
        test = list(samples(TOPICS[0],[3]))
        models = [lambda s:np.array([len(s),s.count("a")])]
        pred = compare(train,test,models)
        altered = compare(train,[(q,s,99) for q,s,_ in test],models)
        for k,v in pred.items():
            np.testing.assert_array_equal(v,altered[k])
            np.testing.assert_array_equal(v[1::2],np.array([1,0,2])[v[::2]])

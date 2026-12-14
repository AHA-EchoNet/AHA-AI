import unittest
from location.run import groups,PLACES,positions,stats,GOLD,TRAIN,NAMES


class Location(unittest.TestCase):
    def test_unique(self):
        self.assertFalse(set(TRAIN)&set(NAMES))
        for train,n in ((True,6144),(False,3072)):
            self.assertEqual(len({tuple(w) for p in PLACES for g in groups(p,train) for w,j,k in g}),n)

    def test_held(self):
        for omit in PLACES:
            for p in PLACES:
                if p!=omit:
                    for g in groups(p,True):
                        for w,j,k in g:
                            self.assertNotIn(" "+omit+" "," "+" ".join(w).lower()+" ")

    def test_actor(self):
        for train in (True,False):
            for p in PLACES:
                for g in groups(p,train):
                    actors={w[positions(w)[k]] for w,j,k in g if k!=3}
                    self.assertEqual(len(actors),1)
                    self.assertEqual([len(positions(w)) for w,j,k in g],[3,3,3,2,3,3])
                    for i in (1,2):
                        w,j,k=g[i]
                        self.assertEqual(w[j+1],"av")
                        self.assertIn([(a,b) for a,b in zip(w,g[i+3][0]) if a!=b],([("av","før")],[("av","etter")]))

    def test_metrics(self):
        self.assertEqual(stats([GOLD]),[3,3,0,0,1,1,0,1,0])
        self.assertEqual(stats([[2,2,0,1,2,0]]),[6,0,3,3,0,0,1,0,6])

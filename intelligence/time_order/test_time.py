import unittest
from collections import Counter
from time_order.run import timed,splits,NAMES,TIMES,probes,groups


class TimeOrder(unittest.TestCase):
    def test_balance(self):
        tr=splits()[0]
        for flag in (False,True):
            rows=list(timed(tr,flag))
            self.assertEqual(len(rows),2048)
            front=Counter(k for w,j,k in rows if w[0]=="I")
            self.assertEqual(front,Counter({0:256,1:256,2:512 if flag else 0}))

    def test_matched(self):
        tr=splits()[0]
        for (w,i,k),(v,j,l) in zip(timed(tr,False),timed(tr,True)):
            self.assertEqual((w[i],k),(v[j],l))
            self.assertCountEqual([t.lower() for t in w],[t.lower() for t in v])
            self.assertFalse(set(w)&set(NAMES))

    def test_unique(self):
        banks=[groups()]+[probes(t) for t in TIMES]
        self.assertEqual(len({tuple(w) for bank in banks for g in bank for w,j,k in g}),6144)

    def test_roles(self):
        for t in TIMES:
            for g in probes(t):
                people=set()
                for w,j,k in g:
                    self.assertEqual(w[j+1]=="av",k==1)
                    if k!=2:
                        people.add([s for s in w if s in NAMES][k])
                self.assertEqual(len(people),1)
                for a,b in zip(g[::2],g[1::2]):
                    self.assertEqual(a[0][a[1]],b[0][b[1]])
                    self.assertCountEqual([s.lower() for s in a[0]],[s.lower() for s in b[0]])

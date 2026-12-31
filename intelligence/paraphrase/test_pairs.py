import unittest
from paraphrase.run import groups,counts,splits,varied,NAMES


class Pairs(unittest.TestCase):
    def test_same_actor(self):
        for group in groups():
            actors=[]
            for w,j,k in group:
                names=[x for x in w if x in NAMES]
                self.assertEqual(w[j+1]=="av",k==1)
                if k!=2:
                    actors.append(names[k])
            self.assertEqual(len(set(actors)),1)

    def test_pairs(self):
        rows=list(groups())
        self.assertEqual(len(rows),256)
        self.assertEqual(len({tuple(w) for g in rows for w,j,k in g}),1536)
        for g in rows:
            for a,b in zip(g[::2],g[1::2]):
                self.assertCountEqual([t.lower() for t in a[0]],[t.lower() for t in b[0]])

    def test_training(self):
        tr=splits()[0]
        alt=list(varied(tr))
        self.assertEqual(sum(a!=b for a,b in zip(tr,alt)),512)
        for (w,i,k),(v,j,l) in zip(tr,alt):
            self.assertEqual((w[i],k),(v[j],l))
            self.assertCountEqual([t.lower() for t in w],[t.lower() for t in v])
            self.assertFalse(set(w)&set(NAMES))

    def test_metrics(self):
        self.assertEqual(counts([[0,0,1,1,2,2],[1,2,1,0,1,2]]),[1,1,2,1,1,2,1,1,1,2,1])

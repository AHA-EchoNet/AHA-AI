import unittest
from direct.run import pairs,summary
from grammar.run import exam,NEW


class Direct(unittest.TestCase):
    def test_matching(self):
        data=list(pairs())
        self.assertEqual(len(data),512)
        self.assertEqual({(p+" "+t,int(j!=g)) for p,q,n,b,g in data for j,t in enumerate(b)},set(exam(NEW)))

    def test_swap(self):
        rows=list(pairs())
        for a,b in zip(rows[::2],rows[1::2]):
            self.assertEqual(a[1:4],b[1:4])
            self.assertNotEqual(a[0],b[0])
            self.assertNotEqual(a[-1],b[-1])
        self.assertEqual(summary([True,False]*256),[256,512,0])

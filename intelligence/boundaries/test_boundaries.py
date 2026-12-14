from boundaries.run import arrange,training,novel
import unittest


class Boundaries(unittest.TestCase):
    def test_match(self):
        for row in training():
            for r in (row,novel(row)):
                a,b=[arrange(r,x)[2].split() for x in (False,True)]
                self.assertEqual(len(a),4)
                self.assertEqual(b,[a[3],a[1],a[0],a[2]])

    def test_keys(self):
        for row in training():
            for front in (False,True):
                _,t,p,_,o,y=arrange(row,front)
                w=p.split()
                if t=="present":
                    self.assertIn(o[y],w)
                    self.assertNotIn(o[1-y],w)
                else:
                    self.assertEqual(o[y],w[dict(first=2 if front else 0,last=3 if front else 2,middle=1)[t]])

import unittest
from reading.run import probes,split


class Reading(unittest.TestCase):
    def test_pairs(self):
        rows=list(probes(split(len)))
        for a,b in zip(rows[::2],rows[1::2]):
            self.assertEqual(a[:2]+a[3:5],b[:2]+b[3:5])
            self.assertNotEqual(a[2],b[2])
            self.assertNotEqual(a[-1],b[-1])

    def test_keys(self):
        for _,task,p,q,opts,g in probes(split(len)):
            words=p.rstrip(".").split()
            if task=="present":
                self.assertIn(opts[g],words)
                self.assertNotIn(opts[1-g],words)
            else:
                self.assertEqual(opts[g],words[{"first":0,"middle":1,"last":2}[task]])

import unittest
from probe import measure, pairs


class Probe(unittest.TestCase):
    def test_balanced(self):
        rows = list(pairs())
        self.assertEqual(len(rows), 48)
        self.assertEqual(sum(r[3] for r in rows), 24)
        self.assertEqual(len({p+" "+q for _,ps,q,_ in rows for p in ps}),96)

    def test_constant(self):
        r = measure(lambda _: 1)[0]["all"]
        self.assertEqual((r["correct"], r["whole"], r["toward"]), (48,0,0))

    def test_direction(self):
        lookup = {p+" "+q: (1 if yes == (i == 0) else -1)
                  for _,ps,q,yes in pairs() for i,p in enumerate(ps)}
        for bias, whole in [(0,48),(5,0)]:
            r = measure(lambda t: bias + lookup.get(t,0))[0]["all"]
            self.assertEqual((r["whole"],r["toward"],r["delta"]), (whole,48,2))

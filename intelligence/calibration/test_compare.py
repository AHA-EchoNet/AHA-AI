import unittest
from compare import analyze
from premise.probe import measure


def sample():
    summary, rows = measure(lambda t: 3.0 if not t else 2.0)
    return dict(summary=summary,rows=rows)


class Comparison(unittest.TestCase):
    def test_ties(self):
        r = analyze(sample())["all"]
        self.assertEqual(r["question"]["ties"],96)
        self.assertEqual(r["question"]["correct"],0)
        self.assertEqual(r["blank"]["gained"],48)
        self.assertEqual(r["blank"]["lost"],48)

    def test_recover(self):
        from premise.probe import pairs
        scores = {p+" "+q: 4.0 if (i==0)==yes else 2.0
                  for _,ps,q,yes in pairs() for i,p in enumerate(ps)}
        summary, rows = measure(lambda t:scores.get(t,3.0))
        r = analyze(dict(summary=summary,rows=rows))["all"]
        self.assertEqual(r["raw"]["whole"],0)
        for m in ("blank","question"):
            self.assertEqual(r[m]["whole"],48)
            self.assertEqual(r[m]["both_directions"],24)

    def test_missing(self):
        d = sample()
        d["rows"].pop()
        self.assertRaises(ValueError, analyze,d)

    def test_invalid(self):
        d = sample()
        d["rows"][0][4][0] = float("nan")
        self.assertRaises(ValueError, analyze,d)

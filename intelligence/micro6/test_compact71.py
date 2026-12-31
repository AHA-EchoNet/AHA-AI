import unittest
from compact71 import ITEMS, Path, json
from train_places import check_context, protect_holdout


class ContextTest(unittest.TestCase):
    def test_boundary(self):
        sample = {"q":[([0]*129, 100), ([0]*127,100)]}
        self.assertEqual(check_context(sample,128),128)
        self.assertRaises(ValueError,check_context,sample,127)

    def test_lengths(self):
        rows = json.loads(Path(__file__).with_name("lengths71.json").read_text())["items"]
        self.assertEqual(set(rows),set(ITEMS))
        self.assertEqual(sum(n>128 for r in rows.values() for n in r["original"]),24)
        self.assertTrue(all(n<=128 for r in rows.values() for n in r["adapted"]+r["control"]))

    def test_leak(self):
        t,y,n = ITEMS["giske_kyrkje"]
        for pair in [dict(adapted=t,yes="A?",no="B?"),dict(yes=y,no=n)]:
            self.assertRaises(ValueError,protect_holdout,{"x":dict(split="train")},{"x":pair})

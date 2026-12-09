import unittest
from collections import Counter,defaultdict
from knowledge import split_for, normalize
from norwegian_context import records

class ContextFixtureTests(unittest.TestCase):
    def test_balanced_pairs_and_groups(self):
        rows=list(records())
        self.assertEqual(len(rows),96)
        self.assertEqual(Counter(split_for(r["group_id"]) for r in rows),
                         {"train":72,"validation":12,"test":12})
        self.assertEqual(len({normalize(r)["fingerprint"] for r in rows}),96)
        groups=defaultdict(list)
        for r in rows:
            groups[r["group_id"]].append(r)
        self.assertEqual(len(groups),48)
        for pair in groups.values():
            self.assertEqual({r["content"]["answer"] for r in pair},{"rød","blå"})
            self.assertEqual(len(pair),2)
            a,b=[r["content"]["question"] for r in pair]
            self.assertEqual(a.replace("rød","blå"),b)

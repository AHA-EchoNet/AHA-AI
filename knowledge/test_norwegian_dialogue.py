import unittest
from collections import Counter, defaultdict
from norwegian_dialogue import records
from knowledge import normalize, split_for

class DialogueTests(unittest.TestCase):
    def test_counts_and_balance(self):
        rows=list(records())
        self.assertEqual(len(rows),192)
        self.assertEqual(len({normalize(r)["fingerprint"] for r in rows}),192)
        self.assertEqual(Counter(split_for(r["group_id"]) for r in rows),
                         {"train":144,"validation":24,"test":24})
        groups=defaultdict(list)
        for r in rows:
            groups[r["group_id"]].append(r)
        self.assertEqual(len(groups),48)
        for group in groups.values():
            self.assertEqual(Counter(r["content"]["answer"] for r in group),{"rød":2,"blå":2})
            self.assertEqual(len({r["canonical_fact_ids"][0] for r in group}),1)

    def test_identical_dialogue_different_time(self):
        rows=list(records())
        for first,corrected in zip(rows[::2],rows[1::2]):
            q1=first["content"]["question"]
            q2=corrected["content"]["question"]
            self.assertEqual(q1.replace("før rettelsen","etter rettelsen"),q2)
            self.assertNotEqual(first["content"]["answer"],corrected["content"]["answer"])

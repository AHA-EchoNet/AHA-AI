import unittest
from collections import Counter, defaultdict
from knowledge import normalize, split_for
from norwegian_syntax import records, SUBJECTS, VERBS


class SyntaxTests(unittest.TestCase):
    def test_counts_and_group_isolation(self):
        rows=list(records())
        self.assertEqual(len(rows),288)
        normalized=[normalize(r) for r in rows]
        self.assertEqual(len({r["id"] for r in normalized}),288)
        self.assertEqual(len({r["fingerprint"] for r in normalized}),288)
        self.assertEqual(Counter(split_for(r["group_id"]) for r in rows),
                         {"train":216,"validation":36,"test":36})
        groups=defaultdict(set)
        for row in rows:
            groups[row["canonical_fact_ids"][0]].add(split_for(row["group_id"]))
        self.assertEqual(len(groups),48)
        self.assertTrue(all(len(s)==1 for s in groups.values()))

    def test_known_lexical_items_held_out_combinations(self):
        pairs=defaultdict(set)
        for row in records():
            _,_,key,_=row["id"].split(":")
            i,j=map(int,key.split("-"))
            pairs[split_for(row["group_id"])].add((i,j))
        train=pairs["train"]
        self.assertEqual({i for i,j in train},set(range(len(SUBJECTS))))
        self.assertEqual({j for i,j in train},set(range(len(VERBS))))
        self.assertFalse(train & pairs["validation"])
        self.assertFalse(train & pairs["test"])
        self.assertFalse(pairs["validation"] & pairs["test"])

    def test_answers_preserve_words_and_order(self):
        rows=list(records())
        first=rows[0]["content"]["answer"]
        self.assertEqual(first,"I dag leser Ada avisen.")
        self.assertEqual(rows[3]["content"]["answer"],"Ada ikke leser avisen")
        self.assertTrue(all(r["source"]["url"].startswith("https://example.invalid/") for r in rows))

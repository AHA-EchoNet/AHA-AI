import unittest
from collections import Counter, defaultdict
from knowledge import normalize, split_for
from norwegian_syntax import records as v1
from norwegian_syntax_v2 import records, order

class SyntaxV2Tests(unittest.TestCase):
    def test_counts_and_old_group_preserved(self):
        rows=list(records())
        self.assertEqual(len(rows),576)
        self.assertEqual(len({normalize(r)["fingerprint"] for r in rows}),576)
        self.assertEqual(Counter(split_for(r["group_id"]) for r in rows),
                         {"train":432,"validation":72,"test":72})
        old={r["canonical_fact_ids"][0]:r["group_id"] for r in v1()}
        self.assertTrue(all(old[r["canonical_fact_ids"][0]]==r["group_id"] for r in rows))

    def test_prompt_variation_same_target(self):
        rows=list(records())
        for a,b in zip(rows[::2],rows[1::2]):
            self.assertNotEqual(a["content"]["question"],b["content"]["question"])
            self.assertEqual(a["content"]["answer"],b["content"]["answer"])
            self.assertEqual(a["group_id"],b["group_id"])

    def test_every_word_can_move(self):
        words=("A","B","C","D")
        positions=defaultdict(set)
        for i in range(8):
            for j in range(6):
                for n in range(6):
                    for v in range(2):
                        for k,w in enumerate(order(words,i,j,n,v).split(", ")):
                            positions[w].add(k)
        self.assertEqual(len(positions),4)
        self.assertTrue(all(p=={0,1,2,3} for p in positions.values()))

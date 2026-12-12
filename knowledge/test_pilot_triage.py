import copy
import unittest
from collections import defaultdict

from knowledge import split_for
from pilot_decisions import prepare, reconcile
from pilot_triage import select, report, sha


class TriageTests(unittest.TestCase):
    def setUp(self):
        group = next(str(i) for i in range(100) if split_for(str(i)) == "train")
        self.items = [dict(sha256=sha("tekst"), text="tekst", group=group, source="speech",
                           split="train", flags=["repetition", "open_ending"])]
        self.rows = prepare(copy.deepcopy(self.items))

    def test_review(self):
        self.assertEqual(report([], self.items, {})["unique_flagged"], 1)
        self.assertEqual(reconcile(self.items, self.rows)["decisions"][0]["decision"], "pending")
        row = self.rows[0]
        row.update(decision="accept", reviewer="tester", rights_basis="fixture")
        with self.assertRaises(ValueError):
            reconcile(self.items, self.rows)
        row["checks"] = dict.fromkeys(row["checks"], True)
        with self.assertRaises(ValueError):
            reconcile(self.items, self.rows)
        row["reason"] = "deliberate repetition"
        receipt = reconcile(self.items, self.rows)
        self.assertFalse(receipt["corpus_created"])
        self.assertNotIn("tekst", str(receipt))

    def test_stale_or_missing(self):
        with self.assertRaises(ValueError):
            reconcile(self.items, [])
        self.rows[0]["item"]["text"] = "altered"
        with self.assertRaises(ValueError):
            reconcile(self.items, self.rows)

    def test_group_round_robin(self):
        pools = defaultdict(lambda: defaultdict(list))
        for source in ("speech", "literature", "municipal"):
            for split in ("train", "validation"):
                for i in range(15):
                    pools[source, split][str(i)] = [(source, split, i)] * 12
        chosen = select(pools)
        self.assertEqual(len(chosen), 363)
        self.assertEqual(len(set(chosen[:15])), 15)

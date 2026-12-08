import unittest
from collections import Counter,defaultdict
from norwegian_domain_reading import records,SEP,DOMAINS
from knowledge import split_for

class DomainReadingTests(unittest.TestCase):
    def test_fixed_inventory_and_domains(self):
        rows=list(records())
        self.assertEqual(len(rows),288)
        self.assertEqual(Counter(split_for(r["group_id"]) for r in rows),
                         {"train":144,"validation":72,"test":72})
        self.assertEqual(len({r["id"] for r in rows}),288)
        for split,domains in DOMAINS.items():
            self.assertEqual({r["title"].split(": ")[1] for r in rows if split_for(r["group_id"])==split},
                             {d for d,_ in domains})

    def test_counterbalanced_pairs_and_abstention(self):
        pairs=defaultdict(list)
        for row in records():
            domain,j,variant,k=row["id"].split(":")[2:]
            pairs[domain,j,k].append(row)
        self.assertEqual(len(pairs),144)
        for (_,_,k),rows in pairs.items():
            self.assertEqual(len(rows),2)
            self.assertEqual(len({r["group_id"] for r in rows}),1)
            self.assertEqual(len({r["content"]["question"].split(SEP)[1] for r in rows}),1)
            self.assertEqual({r["content"]["answer"] for r in rows},
                             {"ukjent"} if k=="2" else {"rød","blå"})

    def test_sources_are_synthetic(self):
        for row in records():
            self.assertIn("Fiktiv øvelse",row["content"]["question"])
            self.assertTrue(row["source"]["url"].startswith("https://example.invalid/"))

import unittest
from collections import Counter,defaultdict
from norwegian_evidence_v2 import records,TEMPLATES,DOMAINS,SEP
from knowledge import split_for

class EvidenceV2Tests(unittest.TestCase):
    def test_inventory_and_held_out_templates(self):
        rows=list(records())
        self.assertEqual(len(rows),1152)
        self.assertEqual(len({r["id"] for r in rows}),1152)
        self.assertEqual(Counter(split_for(r["group_id"]) for r in rows),
                         {"train":768,"validation":192,"test":192})
        self.assertFalse(set(TEMPLATES["test"])&set(TEMPLATES["train"]))
        for split in DOMAINS:
            part=[r for r in rows if split_for(r["group_id"])==split]
            self.assertEqual({r["id"].split(":")[2] for r in part},{d for d,_ in DOMAINS[split]})
            self.assertEqual({r["id"].split(":")[4] for r in part},set(TEMPLATES[split]))
            self.assertEqual(sum(r["content"]["answer"]=="ukjent" for r in part),len(part)//2)

    def test_swapped_pairs_and_two_unknown_types(self):
        groups=defaultdict(list)
        for row in records():
            domain,j,template,variant,k=row["id"].split(":")[2:]
            groups[domain,j,template,k].append(row)
        for key,rows in groups.items():
            self.assertEqual(len(rows),2)
            self.assertEqual(len({r["group_id"] for r in rows}),1)
            self.assertEqual(len({r["content"]["question"].split(SEP)[1] for r in rows}),1)
            self.assertEqual({r["content"]["answer"] for r in rows},
                             {"rav","jade"} if key[-1] in ("0","1") else {"ukjent"})

    def test_no_exact_question_duplicates(self):
        rows=list(records())
        self.assertEqual(len({r["content"]["question"] for r in rows}),len(rows))

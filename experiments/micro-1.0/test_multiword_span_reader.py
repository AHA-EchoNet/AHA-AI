import unittest
from dataclasses import replace
from collections import Counter,defaultdict
import torch
from multiword_span_reader import examples,encode,pack,choose,tensorize,Reader,NAMES,VALUES,PATTERNS

class MultiwordTests(unittest.TestCase):
    def test_inventory_and_unseen_vocabulary(self):
        for split,n in (("train",960),("validation",240),("test",240)):
            rows=list(examples(split))
            self.assertEqual(len(rows),n)
            self.assertEqual(len({(r.group,r.variant,r.kind) for r in rows}),n)
        for data in (NAMES,VALUES,PATTERNS):
            self.assertFalse(set(data["train"])&set(data["test"]))
        rows=list(examples("test"))
        self.assertEqual(Counter(len(r.answer.split()) for r in rows if r.answer!="ukjent"),{1:32,2:32,3:32})

    def test_all_spans_available_and_gold_not_input(self):
        for row in examples("test"):
            x,l,y=pack(row)
            _,_,spans=encode(row.source,row.question)
            self.assertTrue(set(row.gold).issubset({v for s in spans for v in s if v is not None}))
            self.assertEqual(choose(row.source,spans,y)["answer"],row.answer)
            self.assertEqual(pack(replace(row,gold=(),answer="ukjent"))[:2],(x,l))

    def test_swapped_pairs(self):
        pairs=defaultdict(list)
        for r in examples("test"):
            pairs[r.group,r.kind].append(r)
        for (_,kind),rows in pairs.items():
            self.assertEqual(len(rows),2)
            self.assertEqual(rows[0].question,rows[1].question)
            self.assertEqual(len({r.answer for r in rows}),2 if kind in ("first","second") else 1)

    def test_abstention_and_invalid_spans(self):
        self.assertEqual(choose("",[],[])["answer"],"ukjent")
        with self.assertRaises(ValueError):
            choose("abc",[[None,None]],[1])
        with self.assertRaises(ValueError):
            encode("tekst.","Fortell alt.")

    def test_model_output_and_padding(self):
        model=Reader().eval()
        x,l,y=tensorize(list(examples("test"))[:4])
        with torch.no_grad():
            scores=model(x,l)
        self.assertEqual(tuple(scores.shape[:2]),tuple(y.shape))
        self.assertTrue(torch.isfinite(scores).all())
        self.assertTrue((scores[:,:,-1]<-1000).all())

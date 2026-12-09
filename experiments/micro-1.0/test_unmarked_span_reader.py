import unittest
from dataclasses import replace
import torch
from unmarked_span_reader import examples,encode,pack,select,tensorize,SpanReader,NAMES,VALUES,PATTERNS

class UnmarkedTests(unittest.TestCase):
    def test_inventory_and_held_out_vocabulary(self):
        for split,n in (("train",960),("validation",240),("test",240)):
            rows=list(examples(split))
            self.assertEqual(len(rows),n)
            self.assertEqual(len({(r.group,r.variant,r.kind) for r in rows}),n)
        for data in (NAMES,VALUES,PATTERNS):
            self.assertFalse(set(data["train"])&set(data["test"]))

    def test_all_words_are_candidates_not_only_gold(self):
        r=next(examples("test"))
        q,x,spans=encode(r.source,r.question)
        valid=[s for row in spans for s in row if s is not None]
        self.assertGreater(len(valid),len(r.gold_spans)+4)
        self.assertNotIn("«",r.source)
        self.assertTrue(set(r.gold_spans).issubset(valid))
        a=pack(r)
        b=pack(replace(r,gold_spans=(),answer="ukjent"))
        self.assertEqual(a[:2],b[:2])
        self.assertNotEqual(a[2],b[2])

    def test_exact_offsets_and_abstention(self):
        for r in examples("test"):
            _,_,spans=encode(r.source,r.question)
            scores=[[1.0 if s in r.gold_spans else 0.0 for s in row] for row in spans]
            result=select(r.source,spans,scores)
            self.assertEqual(result["answer"],r.answer)
            if r.answer!="ukjent":
                self.assertIn(result["span"],r.gold_spans)
            else:
                self.assertIsNone(result["span"])
        self.assertEqual(select("",[],[])["answer"],"ukjent")
        with self.assertRaises(ValueError):
            select("test",[[(0,4)]],[[float("nan")]])

    def test_query_and_length_bounds(self):
        with self.assertRaises(ValueError):
            encode("En tekst.","Fortell alt.")
        with self.assertRaises(ValueError):
            encode("a "*100,"Hva er kode for Ada?")
        _,x,spans=encode("","Hva er kode for Ada?")
        self.assertEqual((x,spans),([],[]))

    def test_model_outputs_all_word_positions(self):
        model=SpanReader().eval()
        q,x,y=tensorize(list(examples("test"))[:3])
        with torch.no_grad():
            scores=model(q,x)
        self.assertEqual(scores.shape,y.shape)
        self.assertTrue(torch.isfinite(scores).all())

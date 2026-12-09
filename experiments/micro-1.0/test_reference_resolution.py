import unittest
from collections import Counter,defaultdict
import torch
from reference_resolution import cases,parse,result,grammar_baseline,encode,tensorize,Resolver,LEXICON,FORMS

class ReferenceTests(unittest.TestCase):
    def test_inventory_and_held_out_nouns(self):
        for split,n in (("train",720),("validation",240),("test",240)):
            rows=list(cases(split))
            self.assertEqual(len(rows),n)
            self.assertEqual(set(Counter(r.kind for r in rows).values()),{n//6})
        nouns=lambda split:{w for words in LEXICON[split].values() for w in words}
        self.assertFalse(nouns("train")&nouns("test"))
        self.assertFalse(set(FORMS["train"])&set(FORMS["test"]))

    def test_baseline_exact_offsets_and_ambiguity(self):
        for row in cases("test"):
            _,spans,_=parse(row.source,row.question)
            actual=grammar_baseline(row.source,row.question)
            self.assertEqual(actual,result(row.source,spans,row.gold))
            self.assertFalse(actual["truth_verified"])
            if actual["span"] is not None:
                self.assertEqual(actual["answer"],row.source[slice(*actual["span"])])

    def test_counterfactual_swap(self):
        groups=defaultdict(list)
        for row in cases("test"):
            if row.kind.startswith("unique"):
                groups[row.group].append(row)
        for a,b in groups.values():
            self.assertEqual(a.question,b.question)
            self.assertEqual((a.gold,b.gold),(1,2))
            self.assertEqual(grammar_baseline(a.source,a.question)["answer"],
                             grammar_baseline(b.source,b.question)["answer"])

    def test_unsupported_and_unknown_lexicon(self):
        q="Hva viser «han» til i denne fiktive listen?"
        self.assertEqual(grammar_baseline("Han gikk hjem.",q)["status"],"unsupported")
        self.assertEqual(grammar_baseline("Først nevnes Arne. Deretter nevnes Per.",q)["status"],"unresolved")
        self.assertEqual(grammar_baseline("Først nevnes gutten. Deretter nevnes mannen.",q)["status"],"unresolved")
        self.assertEqual(grammar_baseline("",q)["status"],"unsupported")
        self.assertEqual(grammar_baseline("Først nevnes gutten. Deretter nevnes bilen.","Hva skjedde?")["status"],"unsupported")

    def test_model_shape_and_gold_separation(self):
        from dataclasses import replace
        rows=list(cases("test"))[:6]
        x,r,y=tensorize(rows)
        x2,r2,y2=tensorize([replace(row,gold=(row.gold+1)%3) for row in rows])
        self.assertTrue(torch.equal(x,x2))
        self.assertTrue(torch.equal(r,r2))
        self.assertFalse(torch.equal(y,y2))
        with torch.no_grad():
            scores=Resolver()(x,r)
        self.assertEqual(tuple(scores.shape),(6,3))
        self.assertTrue(torch.isfinite(scores).all())

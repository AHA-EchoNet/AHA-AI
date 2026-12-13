import unittest
from academy_teacher_13 import cases, teach, tokenizer, SIGNALS
from academy_norwegian_12 import encode


class TeacherTests(unittest.TestCase):
    def test_polarity(self):
        for signal in SIGNALS:
            expected = {"ja":"støtte","nei":"motstand"}.get(signal,"uavklart")
            self.assertEqual(teach([("A",signal)])[0],expected)
        with self.assertRaises(ValueError):
            teach([("A","usikker")])

    def test_all_pairs(self):
        for a in SIGNALS:
            for b in SIGNALS:
                pair = [("A",a),("B",b)]
                self.assertEqual(teach(pair),teach(pair[::-1]))
                votes = {a,b} & {"ja","nei"}
                expected = {frozenset(["ja"]):"støtte",frozenset(["nei"]):"motstand",
                            frozenset(["ja","nei"]):"konflikt",frozenset():"uavklart"}
                self.assertEqual(teach(pair)[0],expected[frozenset(votes)])

    def test_split(self):
        train,held = [list(cases(s)) for s in ("train","validation")]
        self.assertEqual((len(train),len(held)),(7128,900))
        self.assertEqual(len({q for _,q,v in train+held}),8028)
        self.assertTrue(all(not q.startswith("X ") for _,q,v in train))
        self.assertEqual(dict((q,v) for _,q,v in held)["X varm? A: ja. B: nei. Vurder:"],"konflikt")

    def test_token_budget(self):
        tok=tokenizer()
        for split in ("train","validation"):
            for row in cases(split):
                encode(tok,row,96)
                self.assertLess(len(tok.encode(" "+row[2])),24)

    def test_stress_is_separate(self):
        other={q for s in ("train","validation") for _,q,v in cases(s)}
        stress=list(cases("stress"))
        self.assertEqual(len(stress),4536)
        self.assertFalse(other & {q for _,q,v in stress})
        tok=tokenizer()
        self.assertLessEqual(max(len(tok.encode(q))+25 for _,q,_ in stress),96)

    def test_reserved_patterns(self):
        import re
        def patterns(split):
            return {tuple(re.findall(r"[A-E]: ([^.]+)\.",q)) for task,q,v in cases(split) if task=="Vurder"}
        a,b=patterns("extension"),patterns("reserved")
        self.assertTrue(a.isdisjoint(b))
        self.assertEqual(len(a|b),1296)
        self.assertTrue(all(len(p)==4 for p in a|b))
        self.assertTrue(all(not q.startswith("X ") and "D:" not in q for _,q,_ in cases("extension")))

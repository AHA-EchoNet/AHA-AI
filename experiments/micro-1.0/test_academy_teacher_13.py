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


class ParagraphTests(unittest.TestCase):
    def test_prompt_isolation(self):
        from academy_teacher_13 import paragraphs,free_probes
        prompts=[q for s in ("train","mix","new") for _,q,v in paragraphs(s)]
        self.assertEqual(len(prompts),13680)
        self.assertEqual(len(set(prompts)),len(prompts))
        self.assertFalse({q for _,q,v in free_probes()} & set(prompts))
        self.assertTrue(all("Publikum" not in q for _,q,v in paragraphs("train")))

    def test_reversed_claim(self):
        from academy_teacher_13 import paragraphs
        opposite={"støtte":"motstand","motstand":"støtte","konflikt":"konflikt","uavklart":"uavklart"}
        for split in ("train","mix","new"):
            r=[(q,v) for task,q,v in paragraphs(split) if task=="Vurder"]
            for (q,v),(p,w) in zip(r[::2],r[1::2]):
                self.assertEqual(q.replace("åpen klokka","stengt klokka"),p)
                self.assertEqual(opposite[v],w)

    def test_context_budget(self):
        from academy_teacher_13 import paragraphs,paragraph_tokenizer,free_probes
        tok=paragraph_tokenizer(list(paragraphs("train")))
        for split in ("train","mix","new"):
            for _,q,v in paragraphs(split):
                self.assertLessEqual(len(tok.encode(q))+25,160)
                self.assertLess(len(tok.encode(" "+v)),24)
        for _,q,v in free_probes():
            self.assertLessEqual(len(tok.encode(q))+25,160)


class HybridTests(unittest.TestCase):
    def test_interpretations(self):
        from academy_teacher_13 import combine
        self.assertEqual(combine("åpen",["stengt","usikkert"])[0],"motstand")
        self.assertEqual(combine("stengt",["stengt","usikkert"])[0],"støtte")
        self.assertEqual(combine("stengt",["åpen","stengt"])[0],"konflikt")
        self.assertEqual(combine("åpen",["usikkert"]*2)[0],"uavklart")
        self.assertIsNone(combine("åpen",["stengt","ukjent"]))

    def test_unseen_clauses(self):
        from academy_teacher_13 import paragraphs,parse_paragraph,readings,free_probes
        known={q for _,q,v in readings()}
        self.assertEqual(len(known),192)
        from academy_teacher_13 import fresh_readings
        fresh={q for _,q,_ in fresh_readings()}
        self.assertEqual(len(fresh),48)
        self.assertFalse(fresh & known)
        for split in ("mix","new"):
            for task,q,v in paragraphs(split):
                if task=="Vurder":
                    _,a,b=parse_paragraph(q)
                    self.assertEqual(all(c+". Tolk:" in known for c in (a,b)),split=="mix")
        self.assertTrue(all(parse_paragraph(q) is None for _,q,v in free_probes()))
        q=next(paragraphs("mix"))[1]
        self.assertIsNone(parse_paragraph(q.replace("Butikken","Kinoen",1)))

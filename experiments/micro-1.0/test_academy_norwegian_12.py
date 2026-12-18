import unittest
from collections import Counter

import academy_norwegian_12 as a
from norwegian_grammar import NOUNS, VERBS


class CurriculumTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.training = a.curriculum(True)
        cls.validation = list(a.grammar("validation")) + list(a.dialogue("validation"))
        cls.tok = a.tokenizer()

    def test_counts(self):
        self.assertEqual(len(a.curriculum(False)),168)
        self.assertEqual(len(self.training),1346)
        self.assertEqual(Counter(r[0] for r in self.validation),dict(
            adjektivsamsvar=32, ordstilling=32, substantiv=12, verbbøying=8,
            kildesvar=32,oppfølging=32))

    def test_no_repeated_questions(self):
        data = self.training + self.validation
        self.assertEqual(len(data),len(set(row[1] for row in data)))

    def test_held_out_words(self):
        for original, extra in [(NOUNS,a.EXTRA_NOUNS),(VERBS,a.EXTRA_VERBS)]:
            reserved = {word for split in ("validation","test") for forms in original[split] for word in forms}
            self.assertFalse(reserved.intersection(word for forms in extra for word in forms))

    def test_no_exam_access(self):
        for make in (a.grammar,a.dialogue):
            with self.assertRaises(ValueError):
                list(make("test"))

    def test_dialogue_split(self):
        for i,name in enumerate(a.PEOPLE):
            for j,item in enumerate(a.ITEMS):
                split = "validation" if i==j else "train"
                pair = [q for _,q,_ in a.dialogue(split) if name+" har en " in q and " "+item+"." in q]
                self.assertEqual(len(pair),8)

    def test_prompt_mask_and_roundtrip(self):
        for row in self.training + self.validation:
            x,y = a.encode(self.tok,row)
            self.assertEqual(len(x),len(y))
            cut = len(self.tok.encode(row[1]))
            self.assertEqual(x[0],a.BOS)
            self.assertEqual(y[:cut],[a.PAD]*cut)
            self.assertEqual(y[-1],a.EOS)
            self.assertEqual(self.tok.decode(y[cut:-1])," "+row[2])
            self.assertEqual(x[1:cut+1],self.tok.encode(row[1]))
            self.assertLessEqual(len(x),128)
            self.assertLess(len(y[cut:-1]),40)

    def test_reject_truncation(self):
        with self.assertRaises(ValueError):
            a.encode(self.tok, self.training[0], block=2)

class ContrastTests(unittest.TestCase):
    def test_separate_prompts(self):
        train = list(a.varied_training())
        validation = list(a.contrast("validation")) + list(a.conflicts("validation"))
        self.assertEqual(len(train), 3234)
        self.assertEqual(len(validation), 224)
        self.assertEqual(len({q for _,q,_ in train+validation}),len(train+validation))

    def test_paired_answers(self):
        rows = list(a.contrast("validation"))
        for i in range(0,len(rows),6):
            group = rows[i:i+6]
            self.assertEqual(len({q.split("Spørsmål:")[0] for _,q,_ in group}), 1)
            self.assertEqual([x[2] for x in group[:3]], [x[2] for x in group[3:]])
            self.assertEqual(len({x[2] for x in group}),3)

    def test_both_polarities(self):
        for split in ("train","validation"):
            rows = list(a.conflicts(split))
            for i in range(0,len(rows),4):
                self.assertEqual([x[2] for x in rows[i:i+4]],["Ja","Nei","Nei","Ja"])

    def test_context_limit(self):
        tok = a.tokenizer()
        for row in list(a.contrast("train")) + list(a.conflicts("train")) + list(a.contrast("validation")) + list(a.conflicts("validation")):
            self.assertLessEqual(len(row[1].encode())+1,128)
            self.assertLessEqual(len(tok.encode(row[1])) + 41,128)

class ParaphraseTests(unittest.TestCase):
    def test_fresh_questions(self):
        questions = lambda forms: {text for group in forms for text in group}
        self.assertFalse(questions(a.PRACTICE_FORMS) & questions(a.FORMS))
        self.assertFalse(set(a.FRESH_FORM) & questions(a.PRACTICE_FORMS+a.FORMS))
        self.assertEqual(len(questions(a.PRACTICE_FORMS)),24)

    def test_paraphrase_data(self):
        rows = list(a.paraphrases("train"))
        held = list(a.paraphrases("validation"))
        self.assertEqual(len(rows),5376)
        self.assertEqual(len(held),96)
        all_questions = [q for _,q,_ in rows + held + list(a.varied_training())]
        self.assertEqual(len(all_questions),len(set(all_questions)))
        self.assertTrue(all(len(q.encode())+41<=128 for _,q,_ in held+rows))

    def test_sentence_split(self):
        train = list(a.sentences("train"))
        held = list(a.sentences("validation"))
        self.assertEqual((len(train),len(held)), (1456,104))
        prompts = [q for _,q,_ in train+held+list(a.varied_training())+list(a.paraphrases("train"))]
        self.assertEqual(len(prompts),len(set(prompts)))
        self.assertFalse({q.split("Spørsmål:")[0] for _,q,_ in train} &
                         {q.split("Spørsmål:")[0] for _,q,_ in held})

    def test_sentence_targets(self):
        self.tok = a.tokenizer()
        for row in list(a.sentences("train"))+list(a.sentences("validation")):
            a.encode(self.tok,row)
            skill,q,answer = row
            self.assertTrue(answer.endswith("."))
            self.assertLess(len(self.tok.encode(" "+answer)), 56)
            colors = [c for c in a.COLORS if c in q]
            if skill == "setning_mangler":
                self.assertEqual(colors,[])
                self.assertIn("ingen",answer)
            elif skill == "setning_motstrid":
                self.assertEqual(len(colors),2)
                self.assertIn("ulike",answer)
            else:
                self.assertIn(colors[0],answer)
                self.assertEqual("Kanskje" in q, "usikkert" in answer)

    def test_explicit_instruction(self):
        tok = a.tokenizer()
        for split in ("train","validation"):
            rows = list(a.sentences(split, True))
            self.assertEqual([(s,q.replace(" Svar med en hel setning.",""),v)
                              for s,q,v in rows], list(a.sentences(split)))
            for row in rows:
                self.assertIn("Svar med en hel setning.", row[1])
                a.encode(tok,row)


class WordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tok = a.word_tokenizer()

    def test_vocab_budget_and_boundaries(self):
        self.assertEqual(self.tok.vocab_size, a.tokenizer().vocab_size)
        for k,b in self.tok.bytes.items():
            if k >= 259:
                self.assertFalse(any(c in b for c in (b" ", b"\n", b".")))

    def test_sentence_compression(self):
        old = a.tokenizer()
        answers = [v for _,_,v in a.sentences("train",True)]
        self.assertLess(sum(len(self.tok.encode(v)) for v in answers),
                        sum(len(old.encode(v)) for v in answers))

    def test_word_context(self):
        for gen in (a.grammar, a.dialogue, a.contrast, a.conflicts, a.paraphrases):
            for row in gen("validation"):
                a.encode(self.tok,row)
        for row in a.sentences("validation",True):
            a.encode(self.tok,row)


class CourseTests(unittest.TestCase):
    def test_course(self):
        tok = a.tokenizer()
        rows = list(a.course("train"))
        held = list(a.course("validation"))
        self.assertEqual((len(rows),len(held)), (896,128))
        self.assertEqual(len({q for _,q,_ in rows+held}),1024)
        for skill,q,v in rows+held:
            a.encode(tok,(skill,q,v))
            self.assertLess(len(tok.encode(" "+v)),56)
            self.assertEqual(" fordi " in v, skill=="setning_fordi")
        self.assertFalse({v for _,_,v in rows} & {v for _,_,v in held})

    def test_order(self):
        for seed in (42,73):
            fixed = a.lesson_order(seed,False)
            mixed = a.lesson_order(seed,True)
            self.assertNotEqual(fixed,mixed)
            self.assertEqual(sorted(mixed),fixed)
            self.assertEqual(mixed[1000:],fixed[1000:])
            self.assertEqual(mixed,a.lesson_order(seed,True))


class ConversationTests(unittest.TestCase):
    def test_dialogue_split(self):
        train = list(a.conversation("train"))
        held = list(a.conversation("validation"))
        self.assertEqual((len(train),len(held)),(1120,160))
        self.assertEqual(len({q for _,q,_ in train+held}),1280)
        self.assertEqual(Counter(s for s,q,v in held)["setning_fremtid"],32)
        for _,q,_ in held:
            self.assertTrue(any(n+" (" in q and item in q.lower()
                                for n,item in zip(a.PEOPLE,a.ITEMS)))

    def test_pronoun_pairs_and_context(self):
        tok = a.tokenizer()
        for split in ("train","validation"):
            rows = list(a.conversation(split))
            pairs = {q:v for _,q,v in rows}
            for row in rows:
                a.encode(tok,row)
                tag,q,v = row
                self.assertLess(len(tok.encode(" "+v)),56)
                if "(han)" in q:
                    self.assertIn("han",v.lower().split())
                    self.assertEqual(pairs[q.replace("(han)","(hun)")].lower(),
                                     v.lower().replace("han","hun"))
                self.assertEqual("skal" in v,tag=="setning_fremtid")

    def test_unseen_answers(self):
        train = (list(a.varied_training())+list(a.paraphrases("train"))+
                 list(a.sentences("train",True))+list(a.course("train"))+
                 list(a.contrast_dialogue("train")))
        seen = {v for _,_,v in train}
        held = list(a.contrast_dialogue("validation"))
        self.assertEqual((len(train),len(held)),(11746,160))
        self.assertEqual(sum(v not in seen for _,_,v in held),48)
        for skill,q,v in held:
            self.assertEqual(skill.startswith("setning_ny_"),v not in seen)
        self.assertFalse({q for _,q,_ in held} & {q for _,q,_ in train})


class ReviewTests(unittest.TestCase):
    def test_identical_dialogue(self):
        old = list(range(16))
        turns = list(range(16,24))
        for policy, count in (("standard",3),("evidence",5)):
            rows = a.review_batch(old,turns,policy)
            self.assertEqual(rows[8:],turns)
            self.assertEqual(sum(8 <= x < 16 for x in rows),count)
            self.assertEqual(len(set(rows)),16)
        self.assertEqual(a.review_batch(old,turns,"standard"),old[3:11]+turns)

    def test_hidden_loss(self):
        self.assertEqual(a.retention([True,True,False],[False,True,True]),
                         dict(before=2,after=2,kept=1,lost=1,gained=1,regression=False))
        self.assertTrue(a.retention([True],[False])["regression"])

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            a.retention([], [True])
        with self.assertRaises(ValueError):
            a.review_batch([], [], "standard")
        with self.assertRaises(ValueError):
            a.review_batch([0]*16,[0]*8,"other")


class AdaptiveTests(unittest.TestCase):
    def test_only_forgotten(self):
        mastered, queue = a.review_queue({1,2,3},{2,4},42)
        self.assertEqual(mastered,{1,2,3,4})
        self.assertEqual(sorted(queue),[1,3])
        self.assertEqual(a.review_queue(mastered,{1,2,3,4},42)[1],[])

    def test_budget_and_protected_slots(self):
        original = list(range(16))
        queue = [0,1,2]
        rows,n = a.prioritize(original,[30,31,32],queue)
        self.assertEqual(n,2)
        self.assertEqual(rows,original[:6]+[32,31]+original[8:])
        self.assertEqual(queue,[0])
        self.assertEqual(original,list(range(16)))

    def test_no_duplicate_or_invented_rows(self):
        rows = list(range(16))
        self.assertEqual(a.prioritize(rows,[4],[0]),(rows,0))
        self.assertEqual(a.prioritize(rows,[],[]),(rows,0))

    def test_training_pool_isolation(self):
        pool = {q for _,q,_ in a.sentences("train",True)}
        self.assertEqual(len(pool),1456)
        self.assertTrue(pool.isdisjoint(q for _,q,_ in a.sentences("validation",True)))


class BalanceTests(unittest.TestCase):
    def test_rotation_and_protected_rows(self):
        pools = {"grammar":[20],"agreement":[21],"syntax":[22]}
        for step,key in enumerate(("agreement","syntax","grammar","syntax")):
            rows = list(range(16))
            result,used = a.balance_review(rows,pools,{k:[0] for k in pools},step)
            self.assertEqual(used,[key])
            self.assertEqual(result[step%2],pools[key][0])
            self.assertEqual(result[2:],rows[2:])
            self.assertEqual(rows,list(range(16)))

    def test_empty_and_duplicate(self):
        rows = list(range(16))
        pools = {"grammar":[5],"agreement":[23],"syntax":[]}
        queues = {"grammar":[0],"agreement":[0],"syntax":[]}
        self.assertEqual(a.balance_review(rows,pools,queues,2)[1],["agreement"])
        self.assertEqual(a.balance_review(rows,pools,queues,4),(rows,[]))
        self.assertEqual(a.balance_review(rows,pools,queues,5),(rows,[]))

    def test_replay_never_uses_validation_prompts(self):
        training = list(a.varied_training())+list(a.course("train"))
        held = list(a.grammar("validation"))+list(a.conflicts("validation"))+list(a.course("validation"))
        self.assertFalse({q for _,q,_ in training} & {q for _,q,_ in held})


class ContextTests(unittest.TestCase):
    def test_disjoint_people(self):
        train = list(a.context_pairs("train"))
        held = list(a.context_pairs("validation"))
        self.assertEqual((len(train),len(held)),(7680,1280))
        self.assertEqual(len(set(q for _,q,_ in train+held)),8960)
        def names(rows):
            return {frozenset(n for n in a.PEOPLE if n in q) for _,q,_ in rows}
        self.assertEqual((len(names(train)),len(names(held))),(24,4))
        self.assertFalse(names(train)&names(held))

    def test_pairs(self):
        for split in ("train","validation"):
            rows = list(a.context_pairs(split))
            for (_,q,v),(_,r,w) in zip(rows[::2],rows[1::2]):
                self.assertNotEqual(v,w)
                self.assertEqual(q.rsplit("?",1)[0].rsplit(" ",1)[0],
                                 r.rsplit("?",1)[0].rsplit(" ",1)[0])
                self.assertIn(v,q)
                self.assertIn(w,r)

    def test_change_only_target(self):
        for tag,q,v in a.context_pairs("validation"):
            if tag.startswith(("ctx_changed","ctx_unchanged")):
                change,question = q.split("Rettelse: ")[1].split(" i stedet. ")
                self.assertEqual(change.split()[0] in question,tag=="ctx_changed")
                self.assertEqual(v==change.split()[-1],tag=="ctx_changed")

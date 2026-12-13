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

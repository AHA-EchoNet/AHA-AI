import unittest
from writing_language_warmup import select_language,language_windows,FAMILIES,BLOCK
from aha_tokenizer import Tokenizer,BOS,EOS,learn


class WritingLanguageWarmupTests(unittest.TestCase):
    def rows(self):
        ids=["demo-1","practice:1","grammar:1","grammar:evidence-v2:1","passage:1"]
        return [dict(id=i,split="train",text="Fiktiv tekst.") for i in ids]

    def test_only_train(self):
        rows=self.rows()
        rows[-1]["split"]="validation"
        with self.assertRaises(ValueError):
            select_language(rows)

    def test_all_families(self):
        r=select_language(self.rows(),limit=1)
        self.assertEqual(set(r),set(FAMILIES))
        self.assertTrue(all(len(v)==1 for v in r.values()))

    def test_missing_family_rejected(self):
        with self.assertRaises(ValueError):
            select_language(self.rows()[:-1])

    def test_windows_preserve_targets(self):
        tok=Tokenizer([])
        text="å"*700
        windows=language_windows(text,tok)
        targets=[i for x,y in windows for i in y]
        self.assertEqual(targets,tok.encode(text)+[EOS])
        self.assertEqual(windows[0][0][0],BOS)
        self.assertTrue(all(len(x)==len(y)<=512 for x,y in windows))

    def test_exact_window_boundaries_preserve_every_shift(self):
        tok = Tokenizer([])
        # Encoded byte lengths plus the EOS target: exact and partial blocks.
        for text in ("", "a", "a"*(BLOCK-2), "a"*(BLOCK-1),
                     "a"*BLOCK, "a"*(2*BLOCK-1), "a"*(2*BLOCK),
                     "å"*700, "norsk 🌍"*200):
            with self.subTest(text_length=len(text)):
                windows = language_windows(text, tok)
                ids = [BOS] + tok.encode(text) + [EOS]
                self.assertEqual([t for x,y in windows for t in x], ids[:-1])
                self.assertEqual([t for x,y in windows for t in y], ids[1:])
                self.assertTrue(all(0 < len(x) == len(y) <= BLOCK for x,y in windows))
                self.assertEqual(len(windows), (len(ids)-2)//BLOCK+1)
                for (x,y),(next_x,next_y) in zip(windows,windows[1:]):
                    self.assertEqual(y[-1], next_x[0])

    def test_learned_tokenizer_keeps_shift_and_record_boundaries(self):
        tok = learn(["norsk språk, norsk språk", "å lære norsk"]*5, 280)
        for text in ("norsk språk"*100, "å lære norsk", ""):
            windows = language_windows(text, tok)
            ids = [BOS] + tok.encode(text) + [EOS]
            self.assertEqual([t for x,y in windows for t in x], ids[:-1])
            self.assertEqual([t for x,y in windows for t in y], ids[1:])
            self.assertTrue(all(0 < len(x) == len(y) <= BLOCK for x,y in windows))

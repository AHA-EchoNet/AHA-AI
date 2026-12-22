import unittest
from writing_language_warmup import select_language,language_windows,FAMILIES
from aha_tokenizer import Tokenizer,BOS,EOS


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

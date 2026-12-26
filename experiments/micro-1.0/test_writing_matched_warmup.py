import unittest
from writing_language_warmup import (
    matched_warmup_batches, language_windows, output_health, BLOCK, PAD
)
from aha_tokenizer import Tokenizer


class MatchedWarmupTests(unittest.TestCase):
    def setUp(self):
        tok = Tokenizer([])
        self.control = [w for s in ("", "norsk", "å"*300) for w in language_windows(s,tok)]
        self.broad = [w for s in ("abc"*31, "ord", "🌍"*200) for w in language_windows(s,tok)]

    def test_all_steps_have_identical_supervised_shapes(self):
        paired, lengths = matched_warmup_batches(self.control,self.broad,80,42)
        self.assertEqual(len(lengths),80)
        for name, batches in paired.items():
            self.assertEqual(len(batches),80)
            self.assertEqual([[len(y) for x,y in b] for b in batches],lengths)
            self.assertTrue(all(len(b)==4 for b in batches))
            self.assertTrue(all(0<len(x)==len(y)<=BLOCK for b in batches for x,y in b))
            self.assertTrue(all(PAD not in y for b in batches for x,y in b))

    def test_every_crop_is_a_contiguous_original_next_token_window(self):
        paired, _ = matched_warmup_batches(self.control,self.broad,24,43)
        for name,pool in (("revision_only",self.control),("broad_language",self.broad)):
            for b in paired[name]:
                for x,y in b:
                    self.assertEqual(x[1:],y[:-1])
                    self.assertTrue(any(any(ox[i:i+len(x)]==x and oy[i:i+len(y)]==y
                                            for i in range(len(ox)-len(x)+1))
                                        for ox,oy in pool))

    def test_deterministic_and_seed_sensitive(self):
        a=matched_warmup_batches(self.control,self.broad,8,42)
        self.assertEqual(a,matched_warmup_batches(self.control,self.broad,8,42))
        self.assertNotEqual(a,matched_warmup_batches(self.control,self.broad,8,44))

    def test_invalid_windows_and_budget_rejected(self):
        for bad in ([],[([],[])],[([1,2],[2])],[([1,2],[1,3])],[([PAD],[1])]):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                matched_warmup_batches(bad,self.broad,1,42)
        for n in (0,81,True):
            with self.subTest(steps=n),self.assertRaises(ValueError):
                matched_warmup_batches(self.control,self.broad,n,42)

    def test_health_preserves_failure_modes_without_quality_claim(self):
        rows=[
            dict(text="",valid_utf8=False,stop="eos",anchor_present=False),
            dict(text=".",valid_utf8=True,stop="eos",anchor_present=False),
            dict(text="Llllllll",valid_utf8=True,stop="length",anchor_present=False),
            dict(text="En norsk setning.",valid_utf8=True,stop="eos",anchor_present=True)
        ]
        self.assertEqual(output_health({"rows":rows}),dict(total=4,valid_utf8=3,
            reached_length_limit=1,with_letters=2,repeated_character_run=1,anchor_present=1))

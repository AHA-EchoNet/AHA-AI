import json
import random
import unittest
from aha_tokenizer import Tokenizer,learn
from literature_intake import passages
from literature_context_profile import ExactCounter,blocks,profile
from test_literature_intake import xml,tar,A,B

class ContextTests(unittest.TestCase):
    def test_exact_ordered_bpe_equivalence(self):
        tok=Tokenizer([(97,97),(259,97),(195,165),(260,261)])
        rng=random.Random(42)
        values=["", "aaaaaaå", "æøå é\n🙂", "aaaaaaaaåå"]
        values+=["".join(rng.choice("abå æø\n🙂") for _ in range(100)) for _ in range(100)]
        counter=ExactCounter(tok)
        for text in values:
            self.assertEqual(counter.ids(text),tok.encode(text))
            self.assertEqual(counter.count(text),len(tok.encode(text)))
    def test_fit_on_synthetic_only_and_exact_count(self):
        tok=learn(["Dette er en fiktiv prøve."]*3,280)
        text="Dette er en fiktiv prøve."
        self.assertEqual(ExactCounter(tok).count(text),len(tok.encode(text)))
    def test_blocks_never_cross_section_or_omitted_content(self):
        x=xml("<div><p>Første avsnitt har nok tekst.</p><p>Andre avsnitt har også tekst.</p>"
              "<p>Kort.</p><p>Tredje avsnitt etter hullet.</p><head>Ny del</head>"
              "<p>Fjerde avsnitt etter overskrift.</p></div>"
              "<div><p>Femte avsnitt i ny seksjon.</p><sp><p>Sjette avsnitt i ny replikk.</p></sp></div>")
        rows,_=passages(x,include_segments=True)
        self.assertEqual([[r["index"] for r in b] for b in blocks(rows)],[[1,2],[4],[5],[6],[7]])
        original,_=passages(x)
        self.assertEqual(original,[{k:v for k,v in r.items() if k not in ("segment","kind")} for r in rows])
    def test_oversize_singleton_not_truncated(self):
        rows,_=passages(B,include_segments=True)
        self.assertEqual(list(blocks(rows,5)),[rows])
    def test_conservation_token_counts_no_leakage(self):
        raw=tar([("secret-a.xml",A),("secret-b.xml",B)])
        tok=Tokenizer([])
        r=profile(raw,tok,"fixture")
        self.assertEqual(r["documents"],2)
        self.assertEqual(r["passages"],3)
        self.assertEqual(r["context_blocks"],3)
        self.assertEqual(r["paragraph_tokens_including_bos_eos"],r["context_tokens_including_bos_eos"])
        self.assertEqual(r["blocks_fitting_context"]["1024"],3)
        self.assertEqual(sum(r["context_token_bands"].values()),3)
        self.assertFalse(r["training_started"])
        self.assertEqual(r["training_approved"],0)
        for forbidden in ("secret-a.xml","secret-b.xml","EDITORIAL SECRET","fiktiv setning"):
            self.assertNotIn(forbidden,json.dumps(r))
    def test_context_blocks_join_adjacent_paragraphs(self):
        x=xml("<div><p>Dette er første lange avsnitt.</p><p>Dette er andre lange avsnitt.</p></div>")
        tok=Tokenizer([])
        r=profile(tar([("x.xml",x)]),tok,"fixture")
        self.assertEqual(r["context_blocks"],1)
        self.assertEqual(r["multi_passage_blocks"],1)
        self.assertEqual(r["passages_in_multi_blocks"],2)
        self.assertEqual(r["paragraph_tokens_including_bos_eos"]-r["context_tokens_including_bos_eos"],1)
if __name__=="__main__":unittest.main()

import json
import random
import shutil
import tempfile
import unittest
from pathlib import Path

from freeze_corpus import freeze
from aha_tokenizer import BOS, EOS, Tokenizer, learn, fit, load, evaluate, merge, FIRST_MERGE

DEMO = Path(__file__).parent/"examples"/"demo.jsonl"


class TokenizerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def corpus(self):
        path = self.root/"corpus"
        freeze([DEMO], path, demo=True)
        return path

    @staticmethod
    def slow_reference(tok, text, boundaries=False):
        seq = list(text.encode("utf-8"))
        for i, pair in enumerate(tok.merges):
            seq = merge(seq, pair, FIRST_MERGE+i)
        return [BOS]+seq+[EOS] if boundaries else seq

    def test_exact_merge_rank_and_overlap(self):
        tok = Tokenizer([(97,97),(259,98),(259,259),(260,97)])
        for text in ["", "a", "aaa", "aaaaa", "aabaabaa", "aabaaaab", "baaaaab", "æaaa😀aab"]:
            for boundaries in [False,True]:
                self.assertEqual(tok.encode(text,boundaries),self.slow_reference(tok,text,boundaries))

    def test_exact_token_ids_with_learned_tables(self):
        rng = random.Random(37041)
        alphabet = "aaabbbæøåÅ é漢🙂\n"
        for _ in range(6):
            data=["".join(rng.choice(alphabet) for _ in range(rng.randrange(16,75))) for _ in range(12)]
            tok=learn(data,330,min_frequency=2)
            for text in data + ["".join(rng.choice(alphabet) for _ in range(rng.randrange(0,150))) for _ in range(22)]:
                self.assertEqual(tok.encode(text),self.slow_reference(tok,text))
                self.assertEqual(tok.decode(tok.encode(text)),text)
                self.assertEqual(tok.encode(text,True),self.slow_reference(tok,text,True))

    def test_norwegian_and_unknown_unicode(self):
        tok = learn(["blåbær blåbær blåbær"], 280)
        text = "ÆØÅ, blåbær, déjà vu, 東京 🌍\n  Hei!"
        self.assertEqual(tok.decode(tok.encode(text)), text)

    def test_compression(self):
        tok = learn(["historie historie historie"], 280)
        self.assertLess(len(tok.encode("historie")), len(b"historie"))

    def test_deterministic(self):
        a = learn(["abba", "baba"], 280)
        b = learn(["baba", "abba"], 280)
        self.assertEqual(a.merges, b.merges)

    def test_boundaries(self):
        tok = Tokenizer([])
        ids = tok.encode("Hei", boundaries=True)
        self.assertEqual((ids[0], ids[-1]), (BOS, EOS))
        self.assertEqual(tok.decode(ids, strip_special=True), "Hei")

    def test_reject_bad_merges(self):
        for pair in [[0, 259], [0, BOS], [True, 2]]:
            with self.assertRaises(ValueError):
                Tokenizer([pair])

    def test_no_cross_document_merges(self):
        tok = learn(["a", "b", "a", "b"], 280)
        self.assertEqual(tok.merges, [])

    def test_demo_requires_opt_in(self):
        with self.assertRaises(ValueError):
            fit(self.corpus(), self.root/"tok.json")

    def test_fit_reads_only_training_split(self):
        corpus = self.corpus()
        shutil.rmtree(corpus/"evaluation")
        shutil.rmtree(corpus/"retrieval")
        (corpus/"trainer"/"validation.jsonl").unlink()
        path = self.root/"tok.json"
        model = fit(corpus, path, vocab_size=280, allow_demo=True)
        tok, loaded = load(path)
        self.assertEqual(loaded["train_sha256"], model["train_sha256"])
        self.assertEqual(tok.vocab_size, model["vocab_size"])

    def test_validation_round_trip(self):
        corpus = self.corpus()
        path = self.root/"tok.json"
        fit(corpus, path, vocab_size=280, allow_demo=True)
        shutil.rmtree(corpus/"evaluation")
        result = evaluate(corpus, path)
        self.assertTrue(result["round_trip"])
        self.assertGreater(result["tokens"], 0)

    def test_modified_training_rejected(self):
        corpus = self.corpus()
        with (corpus/"trainer"/"train.jsonl").open("ab") as f:
            f.write(b"x")
        with self.assertRaisesRegex(ValueError, "checksum"):
            fit(corpus, self.root/"tok.json", allow_demo=True)

    def test_no_overwrite(self):
        corpus = self.corpus()
        path = self.root/"tok.json"
        fit(corpus, path, 280, allow_demo=True)
        with self.assertRaises(FileExistsError):
            fit(corpus, path, 280, allow_demo=True)

    def test_invalid_utf8_rejected(self):
        with self.assertRaises(UnicodeDecodeError):
            Tokenizer([]).decode([255])


if __name__ == "__main__":
    unittest.main()

import unittest
from catalog import counts, prompts, Snapshot


class CatalogTest(unittest.TestCase):
    def test_nested(self):
        q = {"question":"A?", "options":["a","b"]}
        self.assertEqual(list(prompts({"sets":[{"questions":[q]}]})),["A?"])

    def test_not_question(self):
        self.assertFalse(list(prompts([{"question":"metadata"},{"answer":"x"}])))

    def test_normalization(self):
        self.assertEqual(counts([" Å b", "a\u030a  B", " "]),
                         dict(distinct=1,total=2,distinct_words_sum=2))

    def test_unknown_path(self):
        from pathlib import Path
        s = Snapshot(Path(__file__).resolve().parents[2])
        with self.assertRaises(ValueError):
            s.read("../outside.json")

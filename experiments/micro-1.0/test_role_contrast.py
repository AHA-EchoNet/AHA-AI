import tempfile
import unittest
from collections import Counter, defaultdict
from pathlib import Path

from role_contrast import cases, fit_position_rule, position_scores, score_contrast, words
from freeze_corpus import freeze
from norwegian_practice import write


class RoleContrastTests(unittest.TestCase):
    def test_same_words_and_candidate_order_with_a_different_correct_answer(self):
        grouped = defaultdict(list)
        for case in cases():
            grouped[case["pair"], case["role"]].append(case)
        self.assertEqual(len(grouped), 12)
        correct_positions = Counter()
        for a,b in grouped.values():
            self.assertEqual(a["choices"], b["choices"])
            aw, bw = words(a["scene"]), words(b["scene"])
            self.assertEqual(Counter(aw), Counter(bw))
            targets = set(map(str.casefold, a["choices"]))
            self.assertEqual([w for w in aw if w in targets],
                             [w for w in bw if w in targets])
            self.assertNotEqual(a["answer"], b["answer"])
            correct_positions[a["choices"].index(a["answer"])] += 1
        self.assertEqual(correct_positions, {0:6, 1:6})

    def test_pair_scoring_cannot_be_won_by_a_fixed_choice(self):
        first = score_contrast(lambda c: c["choices"][0])
        self.assertEqual(first["questions"], 24)
        self.assertEqual(first["per_role"]["person"]["correct"], 6)
        self.assertEqual(first["per_role"]["object"]["correct"], 6)
        self.assertEqual(first["pairs_all_four_correct"], 0)
        oracle = score_contrast(lambda c: c["answer"])
        self.assertEqual(oracle["pairs_all_four_correct"], 6)
        self.assertEqual(oracle["per_role"]["person"]["both_correct"], 6)
        missing_one = score_contrast(
            lambda c: "" if (c["pair"],c["variant"],c["role"]) == ("skuffen","A","person")
            else c["answer"])
        self.assertEqual(missing_one["pairs_all_four_correct"], 5)
        self.assertEqual(missing_one["per_role"]["person"]["both_correct"], 5)
        self.assertEqual(missing_one["per_role"]["object"]["both_correct"], 6)

    def test_position_rule_reproduces_legacy_scores_and_cannot_fit_on_test(self):
        with self.assertRaisesRegex(ValueError, "only training"):
            fit_position_rule([{"kind":"quiz", "split":"test"}])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            practice = root/"practice.jsonl"
            write(practice)
            corpus = root/"corpus"
            freeze([practice],corpus,demo=True)
            r = position_scores(corpus)["scores"]
            self.assertEqual(r["validation"], {"person":{"correct":16,"questions":16},
                                                "object":{"correct":8,"questions":16}})
            self.assertEqual(r["test"], {"person":{"correct":16,"questions":16},
                                          "object":{"correct":16,"questions":16}})

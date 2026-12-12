import unittest

import torch



class BalanceTests(unittest.TestCase):
    def test_retained_targets(self):
        # Load the trainer after discovery so its knowledge path cannot shadow sibling tests.
        from academy_balance import answer_batch
        from aha_tokenizer import BOS, PAD, Tokenizer
        tok = Tokenizer([])
        pairs = [("Hvem?", "Ina"), ("Hvor reiser vi?", "Bodø")]
        x, y = answer_batch(tok, pairs)
        for i, (prompt, answer) in enumerate(pairs):
            prefix = [BOS] + tok.encode(prompt)
            target = tok.encode(" " + answer)
            self.assertEqual(x[i, :len(prefix)].tolist(), prefix)
            self.assertEqual(y[i][y[i] != PAD].tolist(), target)
            self.assertEqual(y[i, len(prefix)-1].item(), target[0])
            self.assertEqual(x[i, len(prefix):len(prefix)+len(target)-1].tolist(), target[:-1])

    def test_disjoint_recall_values(self):
        from academy_balance import TASKS
        for train, test, values, unseen in TASKS.values():
            self.assertNotEqual(train, test)
            self.assertFalse(set(values) & set(unseen))
            self.assertEqual(len(set(unseen)), 4)

    def test_static_preference_cannot_solve_pairs(self):
        from academy_balance import held_out
        from aha_tokenizer import Tokenizer

        class Static(torch.nn.Module):
            def forward(self, ids):
                return torch.arange(259, dtype=torch.float32).expand(*ids.shape, 259)

        scores = held_out(Static(), Tokenizer([]))
        for wins, both in scores.values():
            self.assertEqual(both, 0)
            self.assertLessEqual(wins, 6)

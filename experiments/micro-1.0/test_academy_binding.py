import random
import unittest


class BindingTests(unittest.TestCase):
    def test_partitions(self):
        from academy_binding import DOMAINS, NAMES
        for partition in [NAMES] + [values for values, _, _ in DOMAINS.values()]:
            words = " ".join(partition).split()
            self.assertEqual(len(words), len(set(words)))

    def test_paired_options_and_fact_order(self):
        from academy_binding import cases, DOMAINS
        rng = random.Random(34)
        for domain in DOMAINS:
            for split in range(3):
                for _ in range(20):
                    a, b, c, d = cases(rng, domain, split)
                    self.assertEqual(a[0], b[0])
                    self.assertEqual(c[0], d[0])
                    self.assertNotEqual(a[0], c[0])
                    self.assertEqual(a[1], c[1])
                    self.assertEqual(b[1], d[1])
                    self.assertLess(a[0].index(" " + a[1] + "."), a[0].index(" " + b[1] + "."))

    def test_constant_preference_fails_full_pairs(self):
        import torch
        from academy_binding import probe
        from aha_tokenizer import Tokenizer

        class Constant(torch.nn.Module):
            def forward(self, x):
                return torch.arange(259, dtype=torch.float32).expand(*x.shape, 259)

        for result in probe(Constant(), Tokenizer([]), 2).values():
            self.assertEqual(result["both"], 0)
            self.assertLessEqual(result["correct"], 24)

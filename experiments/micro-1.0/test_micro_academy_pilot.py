import unittest

import torch
from torch.nn import functional as F

# Load the sibling experiment explicitly; knowledge has an identically named module.
import importlib.util
from pathlib import Path
_spec = importlib.util.spec_from_file_location("micro_academy_pilot_local", Path(__file__).with_name("academy_pilot.py"))
_pilot = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_pilot)
expanded_pairs = _pilot.expanded_pairs
from train import Micro, PAD, total_loss


class AcademyChecks(unittest.TestCase):
    def test_matched_choices(self):
        cases = expanded_pairs()
        self.assertEqual({name: len(rows) for name, rows in cases.items()},
                         {"grammar": 36, "comprehension": 36, "reasoning": 36})
        for rows in cases.values():
            for left, right, a, b in rows:
                self.assertNotEqual(left, right)
                self.assertNotEqual(a, b)

    def test_trim_preserves_loss_and_gradients(self):
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(51)
            for block in (1024, 4096):
                model = Micro(259, block=block, width=16, heads=2, layers=1)
                x = torch.tensor([[1, 2, 3, PAD, PAD], [4, 5, 6, 7, PAD]])
                y = torch.tensor([[2, 3, PAD, PAD, PAD], [5, PAD, 7, 8, PAD]])
                reference = F.cross_entropy(model(x).flatten(0, 1), y.flatten(),
                                            ignore_index=PAD, reduction="sum")
                reference.backward()
                expected = [p.grad.clone() for p in model.parameters()]
                model.zero_grad(set_to_none=True)
                actual = total_loss(model, x, y)
                actual.backward()
                torch.testing.assert_close(actual, reference)
                for parameter, gradient in zip(model.parameters(), expected):
                    torch.testing.assert_close(parameter.grad, gradient, atol=1e-5, rtol=1e-4)

import unittest
from dialectical_finetune import load_cases, examples

class DialecticalTrainingTests(unittest.TestCase):
    def test_disjoint_balanced_splits(self):
        train, validation, benchmark = load_cases()
        self.assertEqual((len(train), len(validation), len(benchmark)), (16, 4, 12))
        for split in (train, validation, benchmark):
            self.assertEqual(sum(c["worth_review"] for c in split) * 2, len(split))
        self.assertEqual(len({c["id"] for c in train+validation+benchmark}), 32)

    def test_both_answer_mappings_and_source_conditions(self):
        train, _, _ = load_cases()
        rows = examples(train, lambda p: list(p.encode()), 2048)
        self.assertEqual(len(rows), 64)
        self.assertEqual(sum(y for _, y in rows), 32)
        self.assertEqual([y for _, y in rows[:4]], [0, 1, 0, 1])
        self.assertNotEqual(rows[0][0], rows[2][0])

    def test_training_never_truncates(self):
        train, _, _ = load_cases()
        with self.assertRaisesRegex(ValueError, "no truncation"):
            examples(train, lambda p: [1]*100, 100)

if __name__ == "__main__":
    unittest.main()

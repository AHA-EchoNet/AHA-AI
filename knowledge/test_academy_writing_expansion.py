import json
import unittest
from academy_writing_expansion import FIXTURE, EXPANSION, combine, report


class WritingExpansionTests(unittest.TestCase):
    def setUp(self):
        self.base = FIXTURE.read_bytes()
        self.extra = EXPANSION.read_bytes()
        self.data = json.loads(self.extra)

    def encode(self):
        return json.dumps(self.data, ensure_ascii=False).encode("utf-8")

    def test_coverage_and_holdout_isolation(self):
        parts = combine(self.base, self.extra)
        self.assertEqual((len(parts["train"]), len(parts["holdout"])), (32, 16))
        self.assertFalse({r["group"] for r in parts["train"]} & {r["group"] for r in parts["holdout"]})
        for rows, count in ((parts["train"],4),(parts["holdout"],2)):
            self.assertEqual(len({r["category"] for r in rows}),8)
            for c in {r["category"] for r in rows}:
                self.assertEqual(sum(r["category"] == c for r in rows),count)

    def test_original_rows_preserved(self):
        original = json.loads(self.base)["examples"]
        parts = combine(self.base, self.extra)
        for split in parts:
            expected = [r for r in original if r["split"] == split]
            self.assertEqual(parts[split][:len(expected)],expected)

    def test_original_digest_rejects_modification(self):
        with self.assertRaises(ValueError):
            combine(self.base + b"\n", self.extra)

    def test_cross_version_group_collision(self):
        self.data["examples"][-1]["group"] = json.loads(self.base)["examples"][0]["group"]
        with self.assertRaises(ValueError):
            combine(self.base,self.encode())

    def test_cross_version_text_collision(self):
        self.data["examples"][-1]["brief"] = json.loads(self.base)["examples"][0]["brief"]
        with self.assertRaises(ValueError):
            combine(self.base,self.encode())

    def test_cross_version_identifier_collision(self):
        self.data["examples"][-1]["id"] = json.loads(self.base)["examples"][0]["id"]
        with self.assertRaises(ValueError):
            combine(self.base,self.encode())

    def test_approval_is_not_inferred(self):
        result = report(self.base,self.extra)
        self.assertEqual(result["training_approved"],0)
        self.assertFalse(result["training_started"])
        self.assertFalse(result["independent_evaluation"])

    def test_expansion_cannot_self_approve(self):
        self.data["examples"][0]["training_approved"] = True
        with self.assertRaises(ValueError):
            combine(self.base,self.encode())

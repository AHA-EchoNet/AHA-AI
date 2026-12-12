import unittest
from source_budget import balanced_budget
from samtale_probe import isolated_plan
from sakspapir_probe import review


class PlanningTests(unittest.TestCase):
    def test_redistribute(self):
        result = balanced_budget({"a": 1, "b": 10, "c": 10}, 9, {"a": 2, "b": 1, "c": 1})
        self.assertEqual(result, {"a": 1, "b": 4, "c": 4})
        self.assertEqual(balanced_budget({"a": 1}, 5, {"a": 1}), {"a": 1})

    def test_repeated_presenter(self):
        rows = [(n, "host", 1, None) for n in range(10)]
        rows.extend((n, str(n), 10, None) for n in range(10))
        plan = isolated_plan(rows)
        self.assertTrue(plan["complete"])
        self.assertEqual(sum(plan["words"].values()) + plan["excluded_words"], 110)
        self.assertEqual(plan["excluded_segments"], 2)

    def test_impossible_split(self):
        self.assertFalse(isolated_plan([(i, "host", 4, None) for i in range(10)])["complete"])

    def test_ocr_overlap(self):
        result = review({"x": [[1, "nno", "To ord"], [2, "TO ORD.", "nb"]]})
        self.assertEqual(result["unique_page_words"], {"nn": 2})
        self.assertEqual(result["counts"]["duplicate_words"], 2)

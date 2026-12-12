import unittest

from cross_source_probe import fingerprint, overlaps
from sakspapir_probe import review


class ArchiveOverlapTests(unittest.TestCase):
    def test_threshold_and_normalization(self):
        self.assertIsNone(fingerprint("ord " * 19))
        key = fingerprint("Ærlig talt! " * 10)
        self.assertIsNotNone(key)
        self.assertEqual(key, fingerprint("ærlig   talt " * 10))
        self.assertNotEqual(key, fingerprint("talt ærlig " * 10))

    def test_six_pairs(self):
        groups = {"a": {1, 2}, "b": {1}, "c": {1, 3}, "d": {4}}
        self.assertEqual(overlaps(groups), {"a_b": 1, "a_c": 1, "a_d": 0,
                                           "b_c": 1, "b_d": 0, "c_d": 0})

    def test_only_first_eligible_page_is_measured(self):
        pages = []
        review({"a": [[1, "nb", "To ord"], [2, "nn", "to ord!"], [3, "nb", ""]]}, pages.append)
        self.assertEqual(pages, ["To ord"])

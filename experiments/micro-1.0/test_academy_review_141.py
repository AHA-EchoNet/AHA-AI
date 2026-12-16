import tempfile
import unittest
from pathlib import Path
from academy_review_141 import review, operate


class Review(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/"cases"
        self.rev = "new"
        self.save("Vurder tekst: Hvorfor stengte hallen? Liv tror at hallen stengte fordi strømmen gikk.")

    def save(self, text):
        self.rev = operate(self.path, "save", self.rev, text)["revision"]

    def test_reopened_conflict(self):
        self.save("Ny opplysning: Rapporten oppgir at hallen stengte på grunn av strømbruddet.")
        self.save("Ny opplysning: Stengingen av hallen skyldtes ikke strømbruddet.")
        r = review(self.path)
        self.assertEqual(r["revision"], self.rev)
        self.assertEqual(r["status"], "konflikt")
        self.assertNotIn("Liv", str(r))
        self.assertEqual([(p["relation"], p["tentative"]) for p in r["comparisons"]],
                         [("compatible_polarity", True), ("conditional_conflict", True),
                          ("conditional_conflict", False)])
        self.assertFalse(r["canonical_write"] or r["truth_verified"] or r["revision_allowed"])

    def test_switch(self):
        self.save("Vurder tekst: Hvorfor stengte parken? Parken stengte etter brannalarmen.")
        r = review(self.path)
        self.assertEqual(r["excluded"], [1])
        self.assertEqual(r["comparisons"], [])
        self.save("Bytt sak: hallen")
        self.assertEqual(review(self.path)["status"], "hypotese")
        self.save("Avslutt årsakssak")
        with self.assertRaises(ValueError):
            review(self.path)

    def test_competing(self):
        self.save("Ny opplysning: Hallen stengte fordi brannalarmen gikk.")
        self.assertEqual(review(self.path)["comparisons"][0]["relation"], "different_propositions")

import copy
import unittest

from academy_evidence_reasoning import source
from academy_evidence_revision import replay, start
from academy_revision_detection import detect
import test_academy_evidence_revision as fixtures


class DetectionTests(unittest.TestCase):
    def setUp(self):
        f = fixtures.RevisionTests()
        f.setUp()
        self.f, self.ledger, self.j = f, f.ledger, f.j
        self.text = "Observasjonen i kurs viser at knowledge ikke er nyttig."

    def scan(self, text):
        return detect(self.ledger, fixtures.row("b", text), [self.j])

    def test_conflict(self):
        before = copy.deepcopy(self.j)
        review, = self.scan(self.text)["reviews"]
        self.assertTrue(review["status_changed"])
        self.assertEqual(replay(self.ledger, review["preview"])[1]["status"],
                         "conflicting_observations")
        self.assertEqual(before, self.j)

    def test_new_support(self):
        review, = self.scan(self.text.replace("ikke ", ""))["reviews"]
        self.assertFalse(review["status_changed"])

    def test_same_origin(self):
        item = source("a", "copy", self.text.replace("ikke ", ""))
        self.assertEqual(detect(self.ledger, item, [self.j])["skipped"][0]["reason"],
                         "repeated_origin")

    def test_internal_contradiction(self):
        item = source("a", "second", self.text)
        preview = detect(self.ledger, item, [self.j])["reviews"][0]["preview"]
        self.assertEqual(replay(self.ledger, preview)[1]["within_origin_conflicts"], ["a"])

    def test_duplicate(self):
        self.assertEqual(detect(self.ledger, fixtures.row("a"), [self.j])["skipped"][0]["reason"],
                         "already_seen")

    def test_locator(self):
        self.assertEqual(detect(self.ledger, fixtures.row("a", self.text), [self.j])
                         ["skipped"][0]["reason"], "locator_changed")

    def test_scope_and_property(self):
        for word in ("kurs", "nyttig"):
            self.assertFalse(self.scan(self.text.replace(word, "annet"))["reviews"])

    def test_free_text(self):
        result = self.scan("Er KUNNSKAP nødvendig for dannelse?")
        self.assertEqual(result["candidates"], [self.ledger["head"]])
        self.assertEqual(len(result["ambiguous"]["dannelse"]), 2)
        self.assertFalse(result["reviews"])

    def test_ambiguous_only(self):
        self.assertFalse(self.scan("Dannelse og plikt.")["candidates"])

    def test_substring(self):
        self.assertFalse(self.scan("Kunnskapsrik.")["candidates"])

    def test_hypothesis_and_report(self):
        for prefix in ("Hypotesen i kurs er", "Rapporten fra kurs sier"):
            result = self.scan(self.text.replace("Observasjonen i kurs viser", prefix))
            self.assertFalse(result["reviews"])
            self.assertEqual(result["skipped"][0]["reason"], "no_observation")

    def test_malformed_tail(self):
        self.assertFalse(self.scan(self.text + " Ukjent.")["reviews"])

    def test_multiple_claims(self):
        target = dict(self.f.target, property="viktig")
        other = start(self.ledger, self.ledger["head"], target, [])
        item = fixtures.row("b", self.text + " " + self.text.replace("nyttig", "viktig"))
        self.assertEqual(len(detect(self.ledger, item, [other, self.j])["reviews"]), 2)

    def test_competing_snapshots(self):
        with self.assertRaises(ValueError):
            detect(self.ledger, fixtures.row("b"), [self.j, self.j])

    def test_superseded(self):
        self.f.fixture.row["synthesis"] = "Alternative interpretation"
        self.ledger = self.f.fixture.add(self.ledger)
        result = self.scan(self.text)
        self.assertFalse(result["reviews"])
        self.assertEqual(result["skipped"][0]["reason"], "inactive_or_outside_window")

    def test_corrupt_source(self):
        with self.assertRaises(ValueError):
            detect(self.ledger, dict(fixtures.row("b"), text=self.text), [self.j])

    def test_multiple_bindings(self):
        f = self.f.fixture
        import academy_concept_dialectical as dialectical
        cases = dialectical.prepare(f.sheet)["cases"]
        case = next(c for c in cases if c["edge"]["target"] == "education"
                    and c["edge"]["source"] == "formation-cultural")
        other = next(r for r in f.decisions["decisions"] if r["case_id"] == case["id"])
        other.update({k: v for k, v in f.row.items() if k != "case_id"})
        ledger = f.add(self.ledger)
        target = dict(self.f.target, subject="formation-cultural")
        journals = [start(ledger, e["id"], target, []) for e in ledger["entries"]]
        item = fixtures.row("b", self.text.replace("knowledge", "formation-cultural"))
        result = detect(ledger, item, journals)
        self.assertFalse(result["reviews"])
        self.assertEqual([s["reason"] for s in result["skipped"]], ["multiple_bindings"] * 2)

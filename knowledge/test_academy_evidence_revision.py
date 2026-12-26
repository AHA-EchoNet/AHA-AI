import json
import unittest

import academy_evidence_reasoning as evidence
import academy_evidence_revision as revision
import test_academy_insight_history as fixtures


def row(origin, wording="Observasjonen i kurs viser at knowledge er nyttig."):
    return evidence.source(origin, origin, wording)


class RevisionTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.InsightHistoryTests()
        self.fixture.setUp()
        self.ledger = self.fixture.add(fixtures.empty())
        self.target = evidence.claim("kurs", "knowledge", "nyttig")
        self.j = revision.start(self.ledger, self.ledger["head"], self.target, [row("a")])

    def update(self, item):
        return revision.revise(self.ledger, self.j, [item], expected_head=self.j["head"])

    def test_conflict_preserves_prior(self):
        before = json.dumps(self.ledger)
        result = self.update(row("b", "Observasjonen i kurs viser at knowledge ikke er nyttig."))
        self.assertEqual(before, json.dumps(self.ledger))
        self.assertFalse(self.j["events"])
        proposal = result["events"][0]["proposal"]
        self.assertEqual(proposal["preserved_support"], ["a"])
        self.assertEqual(proposal["challenges"], ["b"])
        self.assertIn("begge retninger", proposal["synthesis"])
        self.j = json.loads(json.dumps(result))
        _, receipt = revision.replay(self.ledger, self.update(row("c")))
        self.assertEqual(receipt["status"], "conflicting_observations")

    def test_no_inference_from_other_material(self):
        for text in ("Hypotesen i kurs er at knowledge er nyttig.",
                     "Rapporten fra kurs sier at knowledge er nyttig.",
                     "Observasjonen i skole viser at knowledge er nyttig."):
            self.assertIsNone(self.update(row("b", text))["events"][0]["proposal"])

    def test_unknown(self):
        self.assertTrue(self.update(row("b", "Uklart."))["events"][0]["proposal"]["requires_manual_parse"])

    def test_stale(self):
        with self.assertRaises(ValueError):
            revision.revise(self.ledger, self.j, [row("b")], expected_head=None)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            self.update(row("a"))

    def test_tamper(self):
        result = self.update(row("b"))
        result["events"][0]["proposal"]["requires_review"] = False
        with self.assertRaises(ValueError):
            revision.replay(self.ledger, result)

    def test_superseded(self):
        self.fixture.row["synthesis"] = "Ny tolkning"
        self.ledger = self.fixture.add(self.ledger)
        self.assertEqual(revision.replay(self.ledger, self.j)[0], [row("a")])
        with self.assertRaises(ValueError):
            self.update(row("b"))

    def test_wrong_subject(self):
        self.target["subject"] = "unrelated"
        with self.assertRaises(ValueError):
            revision.start(self.ledger, self.ledger["head"], self.target, [])

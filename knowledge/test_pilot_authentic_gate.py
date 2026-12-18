import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pilot_authentic_gate import prepare_handoff, from_archives, evaluation_from_archives
from pilot_corpus_package import build_package, write_package
from pilot_decisions import prepare
from pilot_holdout import prepare_holdout
from pilot_holdout_review import prepare_review, CHECKS
from pilot_rights_registry import prepare_registry
from pilot_training_plan import config
from test_pilot_holdout import row
from test_pilot_rights_registry import REVISIONS, TODAY, grant, accept


class AuthenticGateTests(unittest.TestCase):
    def setUp(self):
        self.items = [row(i + offset, split, group=i % groups)
                      for split, count, groups, offset in
                      (("train", 100, 10, 1000), ("validation", 20, 3, 2000))
                      for i in range(count)]
        self.registry = prepare_registry(self.items, REVISIONS)
        for scope in self.registry["scopes"]:
            grant(scope)
        self.review = prepare(self.items)
        for entry in self.review:
            accept(entry)
        self.candidates = [row(i + 3000, source="literature" if i < 12 else "municipal",
                               group=i % 5) for i in range(24)]
        self.holdout = prepare_holdout(self.items, self.candidates, REVISIONS)
        self.holdout_review = prepare_review(self.holdout)
        for entry in self.holdout_review["rows"]:
            entry.update(decision="accept", reviewer="Independent fixture",
                         basis="Synthetic evaluation permission",
                         evidence_url="https://example.invalid/evaluation",
                         evidence_sha256="e"*64, reviewed_on=TODAY.isoformat(),
                         checks=dict.fromkeys(CHECKS, True))
        self.settings = config(preset="small", steps=2, batch=2, vocab=280, interval=1)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.package = Path(self.temp.name) / "package"
        _, files = build_package(self.items, REVISIONS, self.registry, self.review,
                                 confirm_public_content=True, today=TODAY)
        write_package(self.package, files)

    def handoff(self):
        return prepare_handoff(self.package, self.items, REVISIONS, self.registry,
                               self.review, self.holdout, self.candidates,
                               self.holdout_review, self.settings, today=TODAY)

    def test_complete_synthetic_evidence_replay(self):
        plan, tok, files, binding = self.handoff()
        self.assertTrue(plan["pilot_data_thresholds_met"])
        self.assertEqual(set(files), {"train.jsonl", "validation.jsonl"})
        self.assertEqual(binding["evaluation_records"], 24)
        self.assertFalse(binding["production_ready"])
        self.assertFalse(plan["training_started"])
        self.assertFalse(plan["authentic_training_authorized"])
        for candidate in self.candidates:
            self.assertNotIn(candidate["text"], json.dumps([plan, tok, files, binding]))

    def test_pending_holdout_stops_before_tokenizer(self):
        self.holdout_review = prepare_review(self.holdout)
        with patch("pilot_authentic_gate.plan_from_verified_files") as fit:
            with self.assertRaisesRegex(ValueError, "Independent evaluation thresholds"):
                self.handoff()
            fit.assert_not_called()

    def test_forged_holdout_and_package_rejected(self):
        previous = copy.deepcopy(self.holdout)
        self.holdout["rows"].pop()
        with self.assertRaisesRegex(ValueError, "holdout evidence mismatch"):
            self.handoff()
        self.holdout = previous
        (self.package / "train.jsonl").write_text("changed", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.handoff()

    def test_training_rights_and_reviewer_guards(self):
        previous = copy.deepcopy(self.registry)
        self.registry["scopes"][0]["permissions"]["training"] = "pending"
        with self.assertRaises(ValueError):
            self.handoff()
        self.registry = previous
        self.holdout_review["rows"][0]["reviewer"] = "Fixture reviewer"
        with self.assertRaisesRegex(ValueError, "reviewer overlaps"):
            self.handoff()

    def test_evaluation_entry_point_returns_only_accepted_rows(self):
        handoff = self.handoff()
        review = copy.deepcopy(self.holdout_review)
        review["rows"][0]["decision"] = "pending"
        self.holdout_review = review
        handoff = self.handoff()
        with patch("pilot_authentic_gate._replay_archives",
                   return_value=(handoff, self.holdout, review)):
            training = from_archives(*([None]*7))
            evaluation, rows = evaluation_from_archives(*([None]*7))
        self.assertEqual(training, evaluation)
        self.assertEqual(len(rows), 23)
        self.assertNotIn(review["rows"][0]["id"], {r["id"] for r in rows})
        self.assertTrue(all(set(r) == {"id", "text", "source", "group"} for r in rows))
        for row in rows:
            self.assertNotIn(row["text"], json.dumps(training))


if __name__ == "__main__":
    unittest.main()

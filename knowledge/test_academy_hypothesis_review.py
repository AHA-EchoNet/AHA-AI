import json
import unittest
from contextlib import closing
import sqlite3

from academy_evidence_reasoning import source
import test_academy_hypothesis_history as fixtures
from pilot_rights_registry import fingerprint


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.HistoryTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.q = self.f.q

    def review(self, checkpoint):
        return self.q.review_mistakes(expected_head=checkpoint["head"])

    def test_clean(self):
        r = self.review(self.f.first)
        self.assertEqual(r["refutations"], [])
        self.assertEqual(r["unresolved"], [])

    def test_single_trigger(self):
        r = self.review(self.f.advance([self.f.label]))
        self.assertEqual(r["failed_predictions"], 3)
        self.assertEqual(r["distinct_triggers"], 1)
        self.assertFalse(r["patterns"][0]["recurring"])
        self.assertEqual(r["patterns"][0]["pattern"], "same_recorded_context")

    def test_original_rule(self):
        r = self.review(self.f.advance([self.f.label]))
        for finding in r["refutations"]:
            self.assertEqual(finding["prior_rule"]["predicts"], "support")
            self.assertEqual(finding["trigger"]["source_id"], self.f.item["id"])
            self.assertEqual(finding["trigger_type"], "new_observation")
            self.assertEqual(finding["evidence"][1]["polarity"], "challenge")

    def test_incomplete(self):
        r = self.review(self.f.advance())
        self.assertEqual(len(r["unresolved"]), 2)
        item, = r["refutations"]
        self.assertEqual(item["missing"], ["period", "method"])
        self.assertEqual(item["pattern"], "missing_context")

    def test_delayed_labels(self):
        b = self.f.advance()
        c = self.q.checkpoint([self.f.label], expected_head=b["head"])
        r = self.review(c)
        self.assertEqual(r["distinct_triggers"], 1)
        self.assertFalse(r["unresolved"])
        self.assertEqual(sum(f["trigger_type"] == "completed_context" for f in r["refutations"]), 2)

    def test_uncertainty_resolved(self):
        b = self.f.advance()
        label = dict(self.f.fx.f.second, source_id=self.f.item["id"])
        r = self.review(self.q.checkpoint([label], expected_head=b["head"]))
        self.assertFalse(r["unresolved"])
        self.assertEqual(len(r["refutations"]), 1)

    def test_no_recount(self):
        b = self.f.advance([self.f.label])
        self.f.fx.f.t.drain(self.f.fx.f.f.support)
        c = self.q.checkpoint(expected_head=b["head"])
        self.assertEqual(self.review(c)["failed_predictions"], 3)

    def test_recurrence(self):
        b = self.f.advance([dict(self.f.fx.f.second, source_id=self.f.item["id"])])
        other = source("d", "fourth", self.f.item["text"])
        self.f.fx.f.t.drain(other)
        c = self.q.checkpoint([dict(self.f.label, source_id=other["id"])], expected_head=b["head"])
        r = self.review(c)
        pattern, = r["patterns"]
        self.assertEqual(pattern["distinct_triggers"], 2)
        self.assertEqual(pattern["checkpoints"], [2, 3])
        self.assertTrue(pattern["recurring"])

    def test_unseen_context(self):
        x = source("d", "4", self.f.item["text"])
        y = source("e", "5", self.f.fx.f.a["text"])
        self.f.fx.f.t.drain(x, y)
        labels = [dict(source_id=z["id"], start=0, period="new", method="m3") for z in (x,y)]
        r = self.review(self.q.checkpoint(labels, expected_head=self.f.first["head"]))
        self.assertEqual(len(r["refutations"]), 2)
        self.assertEqual(r["failed_predictions"], 0)
        self.assertTrue(all(f["prior_rule"] is None for f in r["refutations"]))

    def test_no_write(self):
        b = self.f.advance()
        before = self.q.hypothesis_history()
        r = self.review(b)
        self.assertFalse(r["canonical_write"])
        self.assertFalse(r["causal_explanation_verified"])
        self.assertEqual(self.q.hypothesis_history(), before)

    def test_replay(self):
        b = self.f.advance()
        r = self.review(b)
        self.assertEqual(self.f.fx.f.f.open_queue().review_mistakes(expected_head=b["head"]),
                         json.loads(json.dumps(r)))
        digest = r.pop("receipt_sha256")
        self.assertEqual(digest, fingerprint(r))

    def test_wrong_head(self):
        self.f.advance()
        with self.assertRaises(ValueError):
            self.review(self.f.first)

    def test_tamper(self):
        with closing(sqlite3.connect(self.q._path)) as db, db:
            db.execute("UPDATE events SET state='rejected'")
        with self.assertRaises(ValueError):
            self.review(self.f.first)

    def test_context_advice(self):
        advice, = self.review(self.f.advance())["recommendations"]
        self.assertEqual(advice["hypothesis"], "origin")
        self.assertIn("metode", advice["checks"][0])
        self.assertIn("tidsrom", advice["checks"][0])
        self.assertFalse(advice["apply_automatically"])

    def test_control_advice(self):
        b = self.f.advance([dict(self.f.fx.f.second, source_id=self.f.item["id"])])
        advice, = self.review(b)["recommendations"]
        self.assertIn("holdes fast", advice["checks"][0])
        self.assertEqual(advice["finding_indexes"], [0])

    def test_repeat_advice(self):
        r = self.review(self.f.advance([self.f.label]))
        self.assertEqual(len(r["recommendations"]), 3)
        for advice in r["recommendations"]:
            self.assertIn("målefeil", advice["checks"][0])

    def test_empty_queue(self):
        from academy_review_queue import ReviewQueue
        q = ReviewQueue(self.q._path.with_name("empty.db"), self.f.fx.f.f.f.ledger)
        self.assertFalse(q.review_mistakes(expected_head=None)["recommendations"])

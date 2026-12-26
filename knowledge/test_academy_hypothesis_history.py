import json
import sqlite3
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

from academy_evidence_reasoning import source
import test_academy_review_hypotheses as fixtures


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.HypothesisTests()
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.q = self.fx.q
        self.fx.run_conflict()
        self.first = self.q.checkpoint(self.fx.labels, expected_head=None)
        self.item = source("a", "third", self.fx.f.b["text"])
        self.label = dict(self.fx.f.first, source_id=self.item["id"])

    def advance(self, labels=()):
        self.fx.f.t.drain(self.item)
        return self.q.checkpoint(labels, expected_head=self.first["head"])

    def state(self, checkpoint, name):
        return next(h for h in checkpoint["tracks"][0]["states"] if h["id"] == name)

    def test_initial(self):
        self.assertEqual(len(self.first["tracks"][0]["states"]), 3)
        self.assertFalse(self.first["canonical_write"])
        self.assertFalse(self.first["truth_verified"])

    def test_refute(self):
        second = self.advance([self.label])
        for k in ("origin", "period", "method"):
            s = self.state(second, k)
            self.assertEqual(s["status"], "refuted")
            self.assertEqual(s["previous_status"], "consistent")
            self.assertEqual(s["reason"]["second"]["source_id"], self.item["id"])
        self.assertEqual(self.q.hypothesis_history()[0], self.first)

    def test_uncertainty(self):
        second = self.advance()
        self.assertEqual(self.state(second, "origin")["status"], "refuted")
        self.assertEqual(self.state(second, "period")["status"], "possible_counterexample")
        self.assertEqual(self.state(second, "method")["reason"]["missing"], ["method"])

    def test_complete_missing(self):
        second = self.advance()
        third = self.q.checkpoint([self.label], expected_head=second["head"])
        self.assertEqual(third["through"], second["through"])
        self.assertEqual(self.state(third, "method")["status"], "refuted")
        self.assertEqual(self.state(third, "method")["previous_status"], "possible_counterexample")

    def test_recovery(self):
        second = self.advance()
        label = dict(self.fx.f.second, source_id=self.item["id"])
        third = self.q.checkpoint([label], expected_head=second["head"])
        self.assertEqual(self.state(third, "method")["status"], "consistent")
        self.assertEqual(self.state(third, "origin")["status"], "refuted")

    def test_restart(self):
        second = self.advance()
        other = self.fx.f.f.open_queue()
        self.assertEqual(other.hypothesis_history(), [self.first, second])
        self.assertEqual(other.checkpoint(expected_head=second["head"]), second)

    def test_duplicate(self):
        result = self.q.checkpoint(self.fx.labels[::-1], expected_head=self.first["head"])
        self.assertEqual(result, self.first)
        self.assertEqual(len(self.q.hypothesis_history()), 1)

    def test_stale(self):
        with self.assertRaises(ValueError):
            self.q.checkpoint(expected_head=None)

    def test_overwrite(self):
        with self.assertRaises(ValueError):
            self.q.checkpoint([dict(self.fx.f.first, method="changed")], expected_head=self.first["head"])

    def test_pending(self):
        self.q.submit(self.item)
        with self.assertRaises(ValueError):
            self.q.checkpoint(expected_head=self.first["head"])
        self.assertEqual(self.q.hypothesis_history(), [self.first])

    def test_older(self):
        second = self.advance()
        with self.assertRaises(ValueError):
            self.q.checkpoint(through=1, expected_head=second["head"])

    def test_stable_head(self):
        self.q.submit(self.item)
        self.assertEqual(self.q.checkpoint(through=1, expected_head=self.first["head"]), self.first)

    def test_tamper(self):
        with closing(sqlite3.connect(self.q._path)) as db, db:
            row = json.loads(db.execute("SELECT body FROM hypothesis_history").fetchone()[0])
            row["truth_verified"] = True
            db.execute("UPDATE hypothesis_history SET body=?", (json.dumps(row),))
        with self.assertRaises(ValueError):
            self.q.hypothesis_history()

    def test_concurrency(self):
        self.fx.f.t.drain(self.item)
        def store(_):
            try:
                self.q.checkpoint(expected_head=self.first["head"])
                return True
            except ValueError:
                return False
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(store, range(2))), 1)
        self.assertEqual(len(self.q.hypothesis_history()), 2)

    def test_verify_after_restart(self):
        second = self.advance()
        third = self.q.checkpoint([self.label], expected_head=second["head"])
        other = self.fx.f.f.open_queue()
        self.assertEqual(other.verify_hypotheses(expected_head=third["head"]), 3)

    def test_truncated(self):
        second = self.advance()
        with closing(sqlite3.connect(self.q._path)) as db, db:
            db.execute("DELETE FROM hypothesis_history WHERE seq=2")
        with self.assertRaises(ValueError):
            self.q.verify_hypotheses(expected_head=second["head"])

    def test_source_changed(self):
        with closing(sqlite3.connect(self.q._path)) as db, db:
            db.execute("UPDATE events SET state='rejected'")
        with self.assertRaises(ValueError):
            self.q.verify_hypotheses(expected_head=self.first["head"])

    def test_retains_refutation_when_more_data_arrives(self):
        second = self.advance([self.label])
        self.fx.f.t.drain(self.fx.f.f.support)
        third = self.q.checkpoint(expected_head=second["head"])
        self.assertEqual(self.state(third, "method")["status"], "refuted")
        self.assertFalse(self.state(third, "method")["changed"])

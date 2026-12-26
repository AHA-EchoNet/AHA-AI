import json
import sqlite3
import unittest
from contextlib import closing

from academy_evidence_reasoning import source
from academy_evidence_revision import replay
import test_academy_review_queue as fixtures


class TimelineTests(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.QueueTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.q = self.f.q

    def drain(self, *items):
        for item in items:
            self.q.submit(item)
        while self.q.process_one() is not None:
            pass
        return self.q.timeline()

    def test_empty(self):
        result = self.q.timeline()
        self.assertEqual(result["through"], 0)
        self.assertIsNone(result["tracks"][0]["proposal"])

    def test_priority_gap(self):
        self.q.submit(self.f.support)
        self.q.submit(self.f.conflict)
        self.assertEqual(self.q.process_one(), self.f.conflict["id"])
        result = self.q.timeline()
        self.assertEqual((result["through"], result["waiting_at"]), (0, 1))
        self.assertFalse(result["tracks"][0]["steps"])
        track = self.drain()["tracks"][0]
        self.assertEqual([s["current"] for s in track["steps"]],
                         ["reported_support", "conflicting_observations"])
        self.assertEqual(track["support_origins"], ["a", "c"])

    def test_repeated_conflict(self):
        result = self.drain(self.f.conflict, source("d", "new", self.f.f.text))
        track = result["tracks"][0]
        self.assertEqual(track["conflict_steps"], [1, 2])
        self.assertTrue(track["repeated_conflict"])
        self.assertIn("metode", track["proposal"]["open_question"])
        _, receipt = replay(self.f.f.ledger, track["preview"])
        self.assertEqual(receipt["challenge_origins"], ["b", "d"])
        self.assertFalse(result["canonical_write"])

    def test_same_origin_no_extra_conflict(self):
        result = self.drain(self.f.conflict, source("b", "copy", self.f.f.text))
        self.assertFalse(result["tracks"][0]["repeated_conflict"])
        self.assertEqual(result["exceptions"][0]["reason"], "repeated_origin")

    def test_internal_conflict(self):
        track = self.drain(self.f.conflict, source("b", "second", self.f.support["text"]))["tracks"][0]
        self.assertEqual(track["within_origin_conflicts"], ["b"])

    def test_locator_collision(self):
        result = self.drain(self.f.conflict, source("b", "1", self.f.support["text"]))
        self.assertEqual(result["exceptions"][0]["reason"], "locator_changed")
        self.assertEqual(result["tracks"][0]["support_origins"], ["a"])

    def test_historical_cutoff(self):
        first = self.drain(self.f.support)
        self.drain(self.f.conflict)
        self.assertEqual(first, self.f.open_queue().timeline(through=1))

    def test_restart_and_immutability(self):
        first = self.drain(self.f.support, self.f.conflict)
        self.assertEqual(json.loads(json.dumps(first)), self.f.open_queue().timeline())
        self.assertEqual(self.f.f.j["events"], [])
        stored = self.q.read(self.f.conflict["id"])[1]["reviews"][0]["preview"]
        self.assertEqual(len(stored["events"]), 1)

    def test_no_inference(self):
        result = self.drain(self.f.text, source("e", "x", "Hypotesen i kurs er at knowledge er nyttig."))
        self.assertFalse(result["tracks"][0]["steps"])
        self.assertEqual(result["exceptions"][0]["reason"], "no_observation")

    def test_invalid_cutoffs(self):
        for limit in (-1, 1, True, 0.5):
            with self.assertRaises(ValueError):
                self.q.timeline(through=limit)

    def edit(self, sql):
        with closing(sqlite3.connect(self.f.path)) as db, db:
            db.execute(sql)

    def test_changed_source(self):
        self.drain(self.f.conflict)
        self.edit("UPDATE events SET source='{}'")
        with self.assertRaises(ValueError):
            self.q.timeline()

    def test_rejected(self):
        self.q.submit(self.f.conflict)
        self.edit("UPDATE events SET source='{}'")
        result = self.drain(self.f.support)
        self.assertEqual(result["exceptions"], [dict(sequence=1, reason="rejected")])
        self.assertEqual(result["through"], 2)

    def test_missing_history(self):
        self.drain(self.f.text, self.f.conflict)
        self.edit("DELETE FROM events WHERE seq=1")
        with self.assertRaises(ValueError):
            self.q.timeline()

    def test_capacity_is_visible(self):
        from unittest.mock import patch
        with patch("academy_evidence_reasoning.MAX_SOURCES", 2):
            result = self.drain(self.f.support, self.f.conflict)
        self.assertEqual(result["exceptions"][0]["reason"], "capacity")
        self.assertEqual(result["exceptions"][0]["sequence"], 2)

    def test_stable_prefix(self):
        first = self.drain(self.f.support)
        self.q.submit(self.f.conflict)
        partial = self.q.timeline()
        self.assertEqual(partial["tracks"], first["tracks"])
        self.assertEqual(partial["waiting_at"], 2)
        self.assertEqual(first, self.q.timeline(through=1))

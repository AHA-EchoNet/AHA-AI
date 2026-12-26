import sqlite3
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from academy_evidence_reasoning import source
from academy_review_queue import ReviewQueue
import test_academy_revision_detection as fixtures


class QueueTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "queue.db"
        self.f = fixtures.DetectionTests()
        self.f.setUp()
        self.q = self.open_queue()
        self.text = source("a", "note", "Kunnskap og dannelse")
        self.conflict = source("b", "1", self.f.text)
        self.support = source("c", "2", self.f.text.replace("ikke ", ""))

    def open_queue(self):
        return ReviewQueue(self.path, self.f.ledger, [self.f.j])

    def test_priority(self):
        for item in (self.text, self.support, self.conflict):
            self.q.submit(item)
        for item in (self.conflict, self.support, self.text):
            self.assertEqual(self.q.process_one(), item["id"])
        self.assertIsNone(self.q.process_one())

    def test_restart(self):
        self.q.submit(self.conflict)
        self.assertEqual(self.open_queue().process_one(), self.conflict["id"])
        state, result = self.open_queue().read(self.conflict["id"])
        self.assertEqual(state, "done")
        self.assertTrue(result["reviews"][0]["status_changed"])
        self.assertFalse(result["canonical_write"])

    def test_duplicate(self):
        self.assertTrue(self.q.submit(self.text))
        self.assertFalse(self.q.submit(self.text))
        self.q.process_one()
        self.assertFalse(self.open_queue().submit(self.text))

    def test_multiple_producers(self):
        with ThreadPoolExecutor(4) as pool:
            self.assertEqual(sum(pool.map(self.q.submit, [self.text] * 16)), 1)

    def test_multiple_consumers(self):
        self.q.submit(self.conflict)
        other = self.open_queue()
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(lambda q: q.process_one(), [self.q, other]))
        self.assertCountEqual(results, [None, self.conflict["id"]])

    def test_fairness_and_fifo(self):
        self.q.submit(self.text)
        items = [source("b", str(i), self.f.text) for i in range(10)]
        for item in items:
            self.q.submit(item)
        for item in items[:8]:
            self.assertEqual(self.q.process_one(), item["id"])
        self.assertEqual(self.open_queue().process_one(), self.text["id"])

    def test_crash_rolls_back(self):
        self.q.submit(self.text)
        with patch("academy_review_queue.detect", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.q.process_one()
        self.assertEqual(self.q.read(self.text["id"]), ("pending", None))
        self.assertEqual(self.open_queue().process_one(), self.text["id"])

    def test_corrupt_record_isolated(self):
        self.q.submit(self.conflict)
        self.q.submit(self.text)
        db = sqlite3.connect(self.path)
        with db:
            db.execute("UPDATE events SET source='{}' WHERE id=?", (self.conflict["id"],))
        db.close()
        self.q.process_one()
        self.assertEqual(self.q.read(self.conflict["id"])[0], "rejected")
        self.assertEqual(self.q.process_one(), self.text["id"])

    def test_invalid_source(self):
        with self.assertRaises(ValueError):
            self.q.submit(dict(self.text, text="changed"))

    def test_context_change(self):
        with self.assertRaises(ValueError):
            ReviewQueue(self.path, self.f.ledger, [])

    def test_snapshot(self):
        self.f.j.clear()
        self.f.ledger.clear()
        self.q.submit(self.conflict)
        self.q.process_one()
        self.assertEqual(self.q.read(self.conflict["id"])[0], "done")

    def test_background(self):
        with self.q.background() as worker:
            self.q.submit(self.text)
            end = time.monotonic() + 5
            while self.q.read(self.text["id"])[0] == "pending" and time.monotonic() < end:
                time.sleep(.01)
            state, result = self.q.read(self.text["id"])
            self.assertEqual(state, "done")
            self.assertTrue(result["candidates"])
            self.assertFalse(result["reviews"])
        self.assertTrue(worker.done())

    def test_context_replaced(self):
        self.q.submit(self.text)
        db = sqlite3.connect(self.path)
        with db:
            db.execute("UPDATE context SET id='changed'")
        db.close()
        for action in (self.q.process_one, lambda: self.q.read(self.text["id"]),
                       lambda: self.q.submit(self.conflict)):
            with self.assertRaises(ValueError):
                action()

    def test_priority_resets_after_drain(self):
        for i in range(8):
            self.q.submit(source("b", str(i), self.f.text))
            self.q.process_one()
        self.q.submit(self.text)
        self.q.submit(source("c", "new", self.f.text))
        self.assertNotEqual(self.q.process_one(), self.text["id"])

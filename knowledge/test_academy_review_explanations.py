import copy
import json
import unittest

from academy_evidence_reasoning import source
from academy_review_explanations import explain
import test_academy_review_timeline as fixtures


class ExplanationTests(unittest.TestCase):
    def setUp(self):
        self.t = fixtures.TimelineTests()
        self.t.setUp()
        self.addCleanup(self.t.doCleanups)
        self.f = self.t.f
        self.q = self.t.q
        self.a = self.f.f.j["initial"]["sources"][0]
        self.b = self.f.conflict
        self.first = dict(source_id=self.a["id"], start=0, period="før", method="m1")
        self.second = dict(source_id=self.b["id"], start=0, period="etter", method="m2")

    def track(self, *annotations):
        return self.q.explain(annotations)["tracks"][0]

    def test_no_conflict(self):
        self.t.drain(self.f.support)
        self.assertEqual(self.track()["alternatives"], [])

    def test_no_invented_context(self):
        self.t.drain(self.b)
        origin, period, method = self.track()["alternatives"]
        self.assertEqual(origin["status"], "consistent_pattern")
        for option in (period, method):
            self.assertEqual(option["status"], "missing_context")
            self.assertEqual(len(option["missing"]), 2)
            self.assertFalse(option["cause_verified"])

    def test_competing(self):
        self.t.drain(self.b)
        track = self.track(self.first, self.second)
        self.assertEqual(track["conclusion"], "competing_patterns")
        for option in track["alternatives"]:
            self.assertEqual(len(option["compatible_examples"]), 2)

    def test_counterexample(self):
        self.t.drain(self.b)
        track = self.track(self.first, dict(self.second, period="før", method="m1"))
        self.assertEqual(track["conclusion"], "one_observed_pattern")
        for option in track["alternatives"][1:]:
            pair, = option["counterexamples"]
            self.assertEqual(pair["support"]["source_id"], self.a["id"])
            self.assertEqual(pair["challenge"]["source_id"], self.b["id"])

    def test_within_origin(self):
        self.t.drain(source("a", "next", self.b["text"]))
        track = self.track()
        self.assertEqual(track["conclusion"], "insufficient_context")
        self.assertEqual(track["alternatives"][0]["status"], "counterexample")

    def test_all_challenged(self):
        other = source("a", "next", self.b["text"])
        self.t.drain(other)
        track = self.track(self.first, dict(self.first, source_id=other["id"]))
        self.assertEqual(track["conclusion"], "all_single_factors_challenged")

    def test_multiple_spans(self):
        text = self.b["text"] + " " + self.a["text"]
        both = source("d", "doc", text)
        self.t.drain(both)
        offset = len(self.b["text"]) + 1
        track = self.track(dict(self.first, source_id=both["id"]),
                           dict(self.second, source_id=both["id"], start=offset))
        self.assertEqual(track["observations"][-1]["period"], "etter")
        self.assertEqual(track["observations"][-2]["period"], "før")

    def test_partial_labels(self):
        self.t.drain(self.b)
        period = self.track(self.first)["alternatives"][1]
        self.assertEqual(period["missing"], [dict(source_id=self.b["id"], start=0)])
        self.assertFalse(period["compatible_examples"])

    def test_counterexample_survives_missing_data(self):
        self.t.drain(self.b, self.f.support)
        period = self.track(self.first, dict(self.second, period="før"))["alternatives"][1]
        self.assertEqual(period["status"], "counterexample")
        self.assertEqual(len(period["missing"]), 1)

    def test_invalid_annotations(self):
        for values in ([self.first, self.first], [self.second], [dict(self.first, start=True)],
                       [dict(self.first, start=7)], [dict(self.first, method=" ")],
                       [dict(self.first, origin="other")], [dict(self.first, period=2)]):
            with self.assertRaises(ValueError):
                self.q.explain(values)

    def test_hypothesis_excluded(self):
        h = source("d", "x", "Hypotesen i kurs er at knowledge er nyttig.")
        self.t.drain(h)
        self.assertFalse(self.track()["alternatives"])
        with self.assertRaises(ValueError):
            self.track(dict(self.first, source_id=h["id"]))

    def test_reproducible(self):
        self.t.drain(self.b)
        result = self.q.explain([self.first, self.second])
        self.assertEqual(json.loads(json.dumps(result)), self.f.open_queue().explain(
            [self.second, self.first]))
        self.assertNotEqual(result["receipt_sha256"], self.q.explain()["receipt_sha256"])
        self.assertFalse(result["canonical_write"])
        self.assertFalse(result["truth_verified"])

    def test_no_mutation(self):
        timeline = self.t.drain(self.b)
        before = copy.deepcopy(timeline)
        explain(self.f.f.ledger, timeline, [self.first])
        self.assertEqual(before, timeline)

    def test_altered_timeline(self):
        timeline = self.t.drain(self.b)
        timeline["through"] += 1
        with self.assertRaises(ValueError):
            explain(self.f.f.ledger, timeline)

    def test_cutoff_and_pending(self):
        self.q.submit(self.b)
        self.assertEqual(self.q.explain()["waiting_at"], 1)
        self.t.drain()
        self.assertFalse(self.q.explain(through=0)["tracks"][0]["alternatives"])
        self.assertTrue(self.track()["alternatives"])

    def test_matched_method(self):
        other = source("a", "next", self.b["text"])
        self.t.drain(other)
        track = self.track(self.first, dict(self.second, source_id=other["id"], period="før"))
        origin, period, method = track["alternatives"]
        self.assertIsNone(origin["matched_pair"])
        self.assertIsNone(period["matched_pair"])
        self.assertEqual(method["matched_pair"]["same"], dict(origin="a", period="før"))
        self.assertEqual(method["matched_pair"]["challenge"]["source_id"], other["id"])

    def test_confounded_pair(self):
        self.t.drain(self.b)
        for track in (self.track(self.first), self.track(self.first, self.second)):
            self.assertFalse(any(o["matched_pair"] for o in track["alternatives"]))

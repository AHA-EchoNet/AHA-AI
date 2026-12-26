import copy
import json
import unittest
from unittest.mock import patch

import test_academy_review_explanations as fixtures
import academy_review_hypotheses as engine
from pilot_rights_registry import fingerprint


def sample(scope, values):
    rows = [dict(origin=o, period=p, method=m, polarity="support" if s else "challenge",
                 ref=dict(source_id=scope, start=i)) for i, (o, p, m, s) in enumerate(values)]
    return dict(entry_id=scope, evidence_sha256=scope, observations=rows,
                claim=dict(scope=scope, subject="knowledge", property="nyttig"))


def report(*tracks):
    data = dict(format="aha-review-explanations-10.9", through=0, waiting_at=None,
                exceptions=[], tracks=list(tracks))
    return dict(data, receipt_sha256=fingerprint(data))


class HypothesisTests(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.ExplanationTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.q = self.f.q
        self.labels = [self.f.first, self.f.second]
        self.values = [("a","1","x",1), ("b","1","x",0)]

    def run_conflict(self):
        self.f.t.drain(self.f.b)
        return self.q.hypothesize(self.labels)["tracks"][0]

    def test_no_conflict(self):
        self.assertEqual(self.q.hypothesize()["tracks"][0]["status"], "no_conflict")

    def test_competing_predictions(self):
        t = self.run_conflict()
        self.assertEqual(len(t["hypotheses"]), 3)
        self.assertEqual(t["examined"], 6)
        plan = t["next_observation"]
        self.assertEqual(plan["separated_pairs"], 2)
        self.assertEqual(sum(plan["baseline"][k] != v for k,v in plan["context"].items()), 1)
        self.assertEqual(plan["if_support_reject"], plan["predictions"]["challenge"])
        self.assertEqual(plan["if_challenge_reject"], plan["predictions"]["support"])

    def test_missing_labels(self):
        self.run_conflict()
        t = self.q.hypothesize()["tracks"][0]
        self.assertEqual(t["missing"], ["period", "method"])
        self.assertEqual(t["replication"]["hypothesis"], "origin")

    def test_xor(self):
        rows = [("a",p,m,p == m) for p in "12" for m in "12"]
        t = engine._track(sample("x", rows))
        h, = t["hypotheses"]
        self.assertEqual(h["fields"], ["period","method"])
        self.assertEqual(len(h["rules"]), 4)
        self.assertTrue(h["falsifier"])

    def test_three_way(self):
        rows = [(o,p,m,(o+p+m).count("1") % 2) for o in "12" for p in "12" for m in "12"]
        t = engine._track(sample("x", rows))
        self.assertEqual([h["id"] for h in t["hypotheses"]], ["origin+period+method"])

    def test_identical_context_opposite_outcomes(self):
        t = engine._track(sample("x", self.values + [("a","1","x",0)]))
        self.assertEqual(t["status"], "no_consistent_rule")
        self.assertEqual(len(t["rejected"]), 7)
        self.assertFalse(t["hypotheses"])

    def test_missing_context(self):
        data = sample("x", [("a","1","x",0), ("a","2","x",1)])
        del data["observations"][0]["period"]
        self.assertEqual(engine._track(data)["status"], "missing_context")

    def test_new_counterexample(self):
        self.run_conflict()
        from academy_evidence_reasoning import source
        other = source("a","new",self.f.b["text"])
        self.f.t.drain(other)
        t = self.q.hypothesize(self.labels + [dict(self.f.second, source_id=other["id"])])["tracks"][0]
        self.assertNotIn("origin", [h["id"] for h in t["hypotheses"]])
        self.assertIn(["origin"], [r["fields"] for r in t["rejected"]])

    def test_bound(self):
        with patch.object(engine, "LIMIT", 1):
            t = self.run_conflict()
            self.assertTrue(t["truncated"])
            self.assertEqual(t["examined"], 1)

    def test_transfer(self):
        a = sample("a", self.values + [("c","1","x",1)])
        b = sample("b", self.values)
        item, = engine.generate(report(a,b))["cross_scope"]
        self.assertEqual(item["test"]["when"], {"origin":"c"})
        self.assertEqual(item["test"]["target"], b["claim"])

    def test_transfer_counterexample(self):
        a = sample("a", self.values)
        b = sample("b", [(o,p,m,not s) for o,p,m,s in self.values])
        item, = engine.generate(report(a,b))["cross_scope"]
        self.assertEqual(item["status"], "counterexample")
        self.assertIsNone(item["test"])

    def test_unrelated(self):
        a, b = sample("a", self.values), sample("b", self.values)
        b["claim"]["property"] = "sterk"
        self.assertFalse(engine.generate(report(a,b))["cross_scope"])

    def test_tampering(self):
        r = self.q.explain()
        r["through"] += 1
        with self.assertRaises(ValueError):
            engine.generate(r)

    def test_replay(self):
        self.run_conflict()
        a = self.q.hypothesize(self.labels)
        b = self.f.f.open_queue().hypothesize(self.labels[::-1])
        self.assertEqual(json.loads(json.dumps(a)), b)
        self.assertFalse(a["canonical_write"])
        self.assertFalse(a["truth_verified"])

    def test_snapshot(self):
        self.q.submit(self.f.b)
        r = self.q.hypothesize()
        self.assertEqual(r["waiting_at"], 1)
        self.run_conflict()
        self.assertEqual(self.q.hypothesize(through=0)["tracks"][0]["status"], "no_conflict")

    def test_no_mutation(self):
        self.run_conflict()
        r = self.q.explain(self.labels)
        before = copy.deepcopy(r)
        engine.generate(r)
        self.assertEqual(r, before)

    def test_combination_from_queue(self):
        from academy_evidence_reasoning import source
        from academy_evidence_revision import start
        from academy_review_queue import ReviewQueue
        f = self.f.f
        journal = start(f.f.ledger, f.f.ledger["head"], f.f.j["initial"]["claim"], [])
        q = ReviewQueue(f.path.with_name("combination.db"), f.f.ledger, [journal])
        texts, labels = [], []
        for period in "12":
            for method in "12":
                text = self.f.a["text"] if period == method else self.f.b["text"]
                labels.append(dict(start=sum(len(s)+1 for s in texts), period=period, method=method))
                texts.append(text)
        item = source("a", "doc", " ".join(texts))
        q.submit(item)
        q.process_one()
        t = q.hypothesize([dict(r, source_id=item["id"]) for r in labels])["tracks"][0]
        self.assertEqual([h["id"] for h in t["hypotheses"]], ["period+method"])

    def test_cross_scope_queue(self):
        from academy_evidence_reasoning import source
        from academy_evidence_revision import start
        from academy_review_queue import ReviewQueue
        f = self.f.f
        journals = [start(f.f.ledger, f.f.ledger["head"], dict(f.f.j["initial"]["claim"], scope=s), [])
                    for s in ("kurs", "skole")]
        q = ReviewQueue(f.path.with_name("contexts.db"), f.f.ledger, journals)
        for row in (self.f.a, self.f.b):
            q.submit(source(row["origin"], "doc", row["text"] + " " +
                            row["text"].replace("kurs", "skole")))
            q.process_one()
        item, = q.hypothesize()["cross_scope"]
        self.assertEqual(item["status"], "replicate")
        self.assertEqual(item["overlap"], 2)

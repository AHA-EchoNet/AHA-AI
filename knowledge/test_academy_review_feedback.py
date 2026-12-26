import json
import unittest
import sqlite3
from contextlib import closing

from academy_review_feedback import _task
import test_academy_hypothesis_history as fixtures


class FeedbackTests(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.HistoryTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.q = self.f.q

    def plan(self, saved):
        return self.q.plan_hypothesis_checks(expected_head=saved["head"])

    def test_no_failure(self):
        self.assertFalse(self.plan(self.f.first)["tasks"])

    def test_missing(self):
        task, = self.plan(self.f.advance())["tasks"]
        self.assertEqual(task["fields"], ["method", "period"])
        self.assertEqual(task["witnesses"][0]["source_id"], self.f.item["id"])

    def test_fill_labels(self):
        saved = self.f.advance()
        new = self.q.checkpoint([self.f.label], expected_head=saved["head"])
        task, = self.plan(new)["tasks"]
        self.assertEqual(task["action"], "recheck_witnesses")
        self.assertEqual(len(task["findings"]), 3)
        self.assertEqual(task["distinct_triggers"], 1)

    def test_partial_fill(self):
        saved = self.f.advance()
        label = dict(self.f.label)
        del label["period"]
        new = self.q.checkpoint([label], expected_head=saved["head"])
        self.assertEqual(self.plan(new)["tasks"][0]["fields"], ["period"])

    def test_alternatives(self):
        saved = self.f.advance([dict(self.f.fx.f.second, source_id=self.f.item["id"])])
        task, = self.plan(saved)["tasks"]
        self.assertEqual(task["action"], "compare_alternatives")
        self.assertGreater(task["observation"]["separated_pairs"], 0)
        self.assertEqual(task["hypotheses"], ["method","period"])

    def test_single_alternative(self):
        saved = self.f.advance([dict(self.f.label, method="m2")])
        task, = self.plan(saved)["tasks"]
        self.assertEqual(task["action"], "replicate_alternative")
        self.assertEqual(task["hypotheses"], ["method"])

    def test_stale(self):
        self.f.advance()
        with self.assertRaises(ValueError):
            self.plan(self.f.first)

    def test_no_mutation(self):
        saved = self.f.advance()
        before = self.q.hypothesis_history()
        plan = self.plan(saved)
        self.assertEqual(self.q.hypothesis_history(), before)
        self.assertFalse(plan["canonical_write"])
        self.assertFalse(plan["automatic_collection"])
        self.assertEqual(plan["training_approved"], 0)

    def test_replay(self):
        saved = self.f.advance()
        reopened = self.f.fx.f.f.open_queue()
        self.assertEqual(json.loads(json.dumps(self.plan(saved))),
                         reopened.plan_hypothesis_checks(expected_head=saved["head"]))

    def test_integrity(self):
        saved = self.f.advance()
        with closing(sqlite3.connect(self.q._path)) as db, db:
            db.execute("UPDATE events SET state='rejected'")
        with self.assertRaises(ValueError):
            self.plan(saved)

    def test_scopes(self):
        t = self.f.first["report"]["tracks"][0]
        f = dict(claim=dict(t["claim"], scope="other"), hypothesis="origin", evidence=[dict(origin="b")])
        self.assertEqual(_task(t,f,{})["action"], "test_transfer")
        self.assertEqual(_task(t,f,{})["replication"]["when"], {"origin":"b"})
        f["evidence"] = [dict(origin="unseen")]
        self.assertIsNone(_task(t,f,{}))
        f["hypothesis"] = "method+period"
        self.assertIsNone(_task(t,f,{}))

    def test_unrelated(self):
        t = self.f.first["report"]["tracks"][0]
        for field in ("property","subject"):
            self.assertIsNone(_task(t,dict(claim=dict(t["claim"], **{field:"other"})),{}))
        self.assertIsNone(_task(t,dict(claim=t["claim"],entry_id="other"),{}))

    def test_two_live_journals(self):
        from academy_review_queue import ReviewQueue
        from academy_evidence_revision import start
        from academy_evidence_reasoning import source
        ledger = self.f.fx.f.f.f.ledger
        journals = [start(ledger, ledger["head"], dict(self.f.first["tracks"][0]["claim"],
                          scope=scope), []) for scope in ("kurs","skole")]
        q = ReviewQueue(self.q._path.with_name("both.db"),ledger,journals)
        for row in (self.f.fx.f.a, self.f.fx.f.b):
            q.submit(source(row["origin"], "both", row["text"]+" "+row["text"].replace("kurs","skole")))
            q.process_one()
        base = q.checkpoint(expected_head=None)
        q.submit(self.f.item)
        q.process_one()
        update = q.checkpoint(expected_head=base["head"])
        local, transfer = q.plan_hypothesis_checks(expected_head=update["head"])["tasks"]
        self.assertEqual(local["action"], "complete_context")
        self.assertEqual(transfer["action"], "test_transfer")
        self.assertEqual(transfer["claim"]["scope"], "skole")
        self.assertEqual(transfer["replication"]["when"], {"origin":"a"})
        self.assertEqual(transfer["replication"]["predicts"], "support")

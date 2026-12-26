import copy
import json
import unittest
from academy_review_progress import progress
from pilot_decisions import prepare
from pilot_holdout_review import prepare_review
from pilot_rights_registry import prepare_registry
from pilot_quality_audit import digest
import test_pilot_rights_registry as fixtures


class ReviewProgressTests(unittest.TestCase):
    def setUp(self):
        self.items=[fixtures.item(1),fixtures.item(2),fixtures.item(3,name="work-b.xml")]
        self.registry=prepare_registry(self.items,fixtures.REVISIONS)
        self.review=prepare(self.items)
        self.holdout={"rows":[]}
        self.exam=prepare_review(self.holdout)

    def run_report(self):
        return progress(self.items,fixtures.REVISIONS,self.registry,self.review,
                        self.holdout,self.exam,today=fixtures.TODAY)

    def test_pending_and_missing_rights_do_not_count_as_ready(self):
        r=self.run_report()
        self.assertEqual(r["splits"]["train"]["record_shortfall"],100)
        self.assertEqual(r["splits"]["train"]["blockers"]["pending_rights_not_current"],3)
        self.assertEqual(r["evaluation"]["record_shortfall"],20)
        self.assertFalse(r["training_authorized"])

    def test_scope_grant_does_not_approve_other_passages(self):
        fixtures.grant(next(s for s in self.registry["scopes"] if s["scope_locator"]=="work-a.xml"))
        fixtures.accept(self.review[0])
        before=copy.deepcopy(self.review)
        r=self.run_report()
        train=r["splits"]["train"]
        self.assertEqual(train["recorded_ready"],1)
        self.assertEqual(train["pending_with_current_rights"],1)
        self.assertEqual(train["record_shortfall"],99)
        self.assertEqual(train["groups"],1)
        self.assertEqual(self.review,before)
        self.assertFalse(r["package_verified"])
        for private in ("Fixture reviewer","work-a.xml",self.items[0]["text"],self.items[0]["sha256"]):
            self.assertNotIn(private,json.dumps(r))

    def test_accepted_without_current_rights_is_blocked(self):
        fixtures.accept(self.review[0])
        r=self.run_report()["splits"]["train"]
        self.assertEqual(r["accepted_blocked"],1)
        self.assertEqual(r["recorded_ready"],0)
        self.assertEqual(r["blockers"]["accept_rights_not_current"],1)

    def test_red_risk_and_wrong_basis_never_count_as_ready(self):
        x=self.items[0]
        x["text"]="Jeg heter Testperson og går hjem nå."
        x["sha256"]=digest(x["text"])
        self.registry=prepare_registry(self.items,fixtures.REVISIONS)
        self.review=prepare(self.items)
        fixtures.grant(next(s for s in self.registry["scopes"] if s["scope_locator"]=="work-a.xml"))
        fixtures.accept(self.review[0])
        self.review[0]["rights_basis"]="Different basis"
        r=self.run_report()["splits"]["train"]
        self.assertEqual(r["recorded_ready"],0)
        self.assertEqual(r["blockers"]["accept_red_risk"],1)
        self.assertEqual(r["blockers"]["accept_rights_basis_mismatch"],1)

    def test_changed_review_is_rejected(self):
        self.review[0]["item"]=dict(self.items[0],locator="changed")
        with self.assertRaises(ValueError):
            self.run_report()


if __name__=="__main__":
    unittest.main()

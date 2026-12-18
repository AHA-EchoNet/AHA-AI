import copy
import json
import unittest
import academy_synthesis as api
import academy_integrated_learning as integrated
import academy_event_learning as events
from pilot_rights_registry import fingerprint
import test_academy_concept_dialectical as fixtures

class SynthesisTests(unittest.TestCase):
    def setUp(self):
        f=fixtures.ConceptDialecticalTests()
        f.setUp()
        f.revision()
        f.row["ratings"]["source_fidelity"]=2
        self.sheet=f.sheet
        self.event=events.event("e","text",f.text)
        empty=integrated.empty()
        self.state=integrated.receive(empty,self.event,expected_sha256=fingerprint(empty))
        s=integrated.session(self.state,self.event["id"],self.sheet)
        self.state=integrated.commit_review(self.state,self.event["id"],self.sheet,f.decisions,
                                         expected_session_sha256=fingerprint(s))
    def context(self):
        return api.context(self.state,self.event["id"],self.sheet)
    def propose(self,**kw):
        return api.propose(self.state,self.event["id"],self.sheet,**kw)
    def test_baseline_prior_and_source(self):
        p=self.propose()
        self.assertEqual(p["status"],"unreviewed_proposal")
        self.assertEqual(p["origin"],"rule_based")
        self.assertEqual(p["quality"]["prior_coverage"],1)
        self.assertTrue(p["eligible_for_local_review"])
        self.assertFalse(p["truth_verified"])
        self.assertFalse(p["quality"]["semantic_novelty_verified"])
        self.assertFalse(p["model_called"])
    def test_generator_requires_opt_in(self):
        with self.assertRaises(ValueError): self.propose(generator=api.baseline)
    def test_generator_adapter(self):
        def generator(c):
            d=api.baseline(c)
            d["synthesis"]="Constructed generator output for review."
            return d
        p=self.propose(generator=generator,allow_model=True)
        self.assertEqual(p["origin"],"caller_generator")
        self.assertIsNone(p["model_called"])
        self.assertEqual(p["draft"]["synthesis"],"Constructed generator output for review.")
    def test_generator_cannot_mutate_input(self):
        before=copy.deepcopy(self.state)
        def generator(c):
            d=api.baseline(c)
            c["incoming"]["text"]="Changed"
            return d
        self.propose(generator=generator,allow_model=True)
        self.assertEqual(before,self.state)
    def test_unmapped_abstains_without_generator(self):
        e=events.event("u","text","En blå bil.")
        state=integrated.receive(self.state,e,expected_sha256=fingerprint(self.state))
        def fail(c):
            raise AssertionError("Must not call generator")
        p=api.propose(state,e["id"],self.sheet,generator=fail,allow_model=True)
        self.assertEqual(p["status"],"abstained")
    def test_bad_anchor(self):
        c=self.context()
        d=api.baseline(c)
        d["incoming_spans"][0]["quote"]="fake"
        with self.assertRaises(ValueError): api.assess(c,d)
    def test_duplicate_anchor(self):
        c=self.context()
        d=api.baseline(c)
        d["incoming_spans"].append(copy.deepcopy(d["incoming_spans"][0]))
        with self.assertRaises(ValueError): api.assess(c,d)
    def test_missing_or_unknown_prior(self):
        c=self.context()
        for ids in ([],["fake"]):
            d=api.baseline(c)
            d["prior_ids"]=ids
            with self.assertRaises(ValueError): api.assess(c,d)
    def test_invalid_fields(self):
        c=self.context()
        for field,value in (("uncertainty",""),("synthesis","x"*2401),("changed",api.baseline(c)["preserved"])):
            d=api.baseline(c)
            d[field]=value
            with self.assertRaises(ValueError): api.assess(c,d)
    def test_generator_cannot_claim_approval(self):
        c=self.context()
        d=api.baseline(c)
        d["truth_verified"]=True
        with self.assertRaises(ValueError): api.assess(c,d)
    def test_no_automatic_commit(self):
        before=copy.deepcopy(self.state)
        p=self.propose()
        self.assertEqual(before,self.state)
        self.assertFalse(p["canonical_write"])
        self.assertEqual(p["training_approved"],0)
        self.assertNotIn(self.event["text"],json.dumps(api.summary(p)))
    def test_deterministic_baseline(self):
        self.assertEqual(self.propose(),self.propose())
    def test_no_source_match_is_not_review_ready(self):
        e=events.event("new","reflection","Dannelse og kunnskap.")
        s=integrated.receive(self.state,e,expected_sha256=fingerprint(self.state))
        p=api.propose(s,e["id"],self.sheet)
        self.assertFalse(p["eligible_for_local_review"])

if __name__=="__main__":
    unittest.main()

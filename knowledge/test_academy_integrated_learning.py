import copy
import json
import unittest
import academy_integrated_learning as api
import academy_event_learning as events
from academy_semantic_contrast import build
from pilot_rights_registry import fingerprint
import test_academy_concept_dialectical as fixtures

class IntegratedLearningTests(unittest.TestCase):
    def setUp(self):
        f=fixtures.ConceptDialecticalTests()
        f.setUp()
        f.revision()
        self.sheet=f.sheet
        self.decisions=f.decisions
        self.row=f.row
        self.row["ratings"]["source_fidelity"]=2
        self.event=events.event("e1","text",f.text)
        self.state=api.receive(api.empty(),self.event,expected_sha256=fingerprint(api.empty()))

    def session(self,state=None):
        return api.session(self.state if state is None else state,self.event["id"],self.sheet)

    def commit(self,state=None):
        state=self.state if state is None else state
        return api.commit_review(state,self.event["id"],self.sheet,self.decisions,
                                 expected_session_sha256=fingerprint(self.session(state)))

    def test_full_cycle(self):
        s=self.session()
        self.assertEqual(s["status"],"review_ready")
        self.assertIn(self.row["case_id"],s["eligible_cases"])
        self.assertTrue(s["contextual"]["rows"])
        result=self.commit()
        self.assertEqual(api.summary(result)["proposals"],1)
        self.assertEqual(result["receipts"][0]["event_id"],self.event["id"])
        self.assertEqual(api.summary(self.state)["proposals"],0)
        self.assertFalse(result["canonical_write"])

    def test_next_review_links_prior(self):
        first=self.commit()
        self.row["synthesis"]="Revised fixture interpretation"
        second=self.commit(first)
        self.assertEqual(len(second["history"]["entries"]),2)
        self.assertEqual(second["receipts"][1]["prior_ids"],[first["history"]["head"]])
        self.assertEqual(second["history"]["entries"][0],first["history"]["entries"][0])

    def test_duplicate_review(self):
        first=self.commit()
        self.assertEqual(self.commit(first),first)

    def test_stale_state(self):
        with self.assertRaises(ValueError):
            api.receive(self.state,self.event,expected_sha256="0"*64)
        with self.assertRaises(ValueError):
            api.commit_review(self.state,self.event["id"],self.sheet,self.decisions,expected_session_sha256="0"*64)

    def test_quality_threshold(self):
        self.row["ratings"]["source_fidelity"]=1
        with self.assertRaises(ValueError): self.commit()

    def test_no_source_link(self):
        e=events.event("other","reflection","Dannelse og kunnskap.")
        state=api.receive(self.state,e,expected_sha256=fingerprint(self.state))
        s=api.session(state,e["id"],self.sheet)
        self.assertEqual(s["status"],"needs_source_or_mapping")
        with self.assertRaises(ValueError):
            api.commit_review(state,e["id"],self.sheet,self.decisions,expected_session_sha256=fingerprint(s))

    def test_missing_competing_evidence(self):
        self.row["evidence"].pop()
        with self.assertRaises(ValueError): self.commit()

    def test_unknown_event(self):
        with self.assertRaises(ValueError): api.session(self.state,"unknown",self.sheet)

    def test_receipt_tampering(self):
        r=self.commit()
        r["receipts"][0]["event_id"]="unknown"
        with self.assertRaises(ValueError): api.validate(r)

    def test_summary_privacy(self):
        r=self.commit()
        self.assertNotIn(self.event["text"],json.dumps(api.summary(r)))
        self.assertEqual(api.summary(r)["training_approved"],0)

    def test_language_exam(self):
        bank=build()
        result=api.exam({k:v["correct_index"] for k,v in bank["answer_key"].items()})
        self.assertEqual(result["language"]["correct"],16)
        self.assertFalse(result["model_evaluation"])

    def test_pending_not_saved(self):
        s=self.session()
        with self.assertRaises(ValueError):
            api.commit_review(self.state,self.event["id"],self.sheet,s["decisions"],expected_session_sha256=fingerprint(s))

if __name__=="__main__":
    unittest.main()

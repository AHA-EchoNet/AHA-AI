import copy
import json
import unittest
import academy_event_learning as api
import academy_insight_history as memory
import test_academy_concept_dialectical as fixture_module

class EventLearningTests(unittest.TestCase):
    def setUp(self):
        fixture=fixture_module.ConceptDialecticalTests()
        fixture.setUp()
        fixture.revision()
        self.history=memory.append_review(memory.empty(),fixture.sheet,fixture.decisions,expected_head=None)
        self.event=api.event("e1","reflection","Dannelse krever kunnskap, men også erfaring.")
    def test_candidate_routing_and_exact_spans(self):
        p=api.plan(self.event,self.history)
        self.assertIn("knowledge",p["concept_candidates"])
        self.assertIn("formation-cultural",p["concept_candidates"])
        self.assertIn("formation-process",p["concept_candidates"])
        for m in p["mentions"]:
            self.assertEqual(self.event["text"][m["start"]:m["end"]],m["original"])
            self.assertIsNone(m["selected_sense"])
        self.assertEqual(len(p["prior_candidates"]),1)
        self.assertEqual(p["history_head"],self.history["head"])
        self.assertFalse(p["automatic_synthesis"])
    def test_rank_questions_and_preserve_uncertainty(self):
        p=api.plan(self.event,self.history)
        self.assertEqual(len(p["questions"][0]["shared_concepts"]),2)
        self.assertLessEqual(len(p["questions"]),8)
        self.assertTrue(all(not q["relation_verified"] for q in p["questions"]))
    def test_unmapped_event_abstains(self):
        p=api.plan(api.event("unknown","text","En blå bil."),self.history)
        self.assertEqual(p["status"],"unmapped")
        self.assertEqual(p["questions"],[])
        self.assertEqual(p["prior_candidates"],[])
    def test_historical_ambiguity(self):
        p=api.plan(api.event("old","text","Han kunde komme."),memory.empty())
        self.assertEqual(p["concept_candidates"],["ability","customer","possibility"])
    def test_exact_words(self):
        self.assertEqual(api.identify("kunderegister dannelsesreise"),[])
        self.assertEqual(len(api.identify("Ære, ære.")),2)
    def test_invalid_sources(self):
        for args in (("","text","abc"),("a","unknown","abc"),("a","text"," "),
                     ("a","text","x"*16001),("a","source","abc")):
            with self.assertRaises(ValueError): api.event(*args)
        self.assertFalse(api.event("a","source","abc","local reference")["source_verified"])
    def test_append_replay_and_no_mutation(self):
        q=api.empty()
        h=copy.deepcopy(self.history)
        r=api.ingest(q,self.event,self.history,expected_head=None)
        self.assertEqual(q,api.empty())
        self.assertEqual(h,self.history)
        self.assertEqual(api.ingest(r,self.event,self.history,expected_head=r["head"]),r)
        self.assertTrue(api.validate(r))
    def test_conflicting_key_and_stale_head(self):
        q=api.ingest(api.empty(),self.event,self.history,expected_head=None)
        with self.assertRaises(ValueError):
            api.ingest(q,api.event("e1","reflection","Annen tekst"),self.history,expected_head=q["head"])
        with self.assertRaises(ValueError):
            api.ingest(q,api.event("e2","text","Ære"),self.history,expected_head=None)
    def test_queue_chain_and_privacy(self):
        q=api.ingest(api.empty(),self.event,self.history,expected_head=None)
        r=api.ingest(q,api.event("e2","observation","En blå bil."),self.history,expected_head=q["head"])
        self.assertEqual(r["entries"][0],q["entries"][0])
        self.assertEqual(r["entries"][1]["previous"],q["head"])
        report=api.summary(r)
        self.assertEqual(report["review_status"],{"needs_review":1,"unmapped":1})
        self.assertNotIn(self.event["text"],json.dumps(report))
        self.assertEqual(report["training_approved"],0)
    def test_detect_mutation(self):
        q=api.ingest(api.empty(),self.event,self.history,expected_head=None)
        for field,value in (("head","wrong"),("canonical_write",True)):
            r=copy.deepcopy(q)
            r[field]=value
            with self.assertRaises(ValueError): api.validate(r)
        changed=copy.deepcopy(self.event)
        changed["text"]="Changed"
        with self.assertRaises(ValueError): api.plan(changed,self.history)
    def test_bounded_queue_capacity(self):
        from unittest.mock import patch
        with patch.object(api,"MAX_EVENTS",1):
            q=api.ingest(api.empty(),self.event,self.history,expected_head=None)
            with self.assertRaises(ValueError):
                api.ingest(q,api.event("e2","text","Ære"),self.history,expected_head=q["head"])
    def test_all_four_event_kinds(self):
        q=api.empty()
        for k in api.KINDS:
            e=api.event(k,k,"Kunnskap",source_reference="fixture" if k=="source" else "")
            q=api.ingest(q,e,self.history,expected_head=q["head"])
        self.assertEqual(api.summary(q)["kinds"],dict.fromkeys(api.KINDS,1))
        self.assertEqual(api.summary(q)["prior_candidates"],4)

if __name__=="__main__":
    unittest.main()

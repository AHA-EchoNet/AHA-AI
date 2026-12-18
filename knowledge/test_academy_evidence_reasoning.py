import unittest
from copy import deepcopy
from academy_evidence_reasoning import source,claim,assess,verify,compare,summary

class EvidenceReasoningTests(unittest.TestCase):
    def setUp(self):
        self.claim=claim("forsok-a","prøven","varm")
        self.pos=source("laboratorium-a","logg:1","Observasjonen i forsok-a viser at prøven er varm.")
        self.neg=source("laboratorium-b","logg:2","Observasjonen i forsok-a viser at prøven ikke er varm.")
    def test_support_and_challenge(self):
        self.assertEqual(assess(self.claim,[self.pos])["status"],"reported_support")
        self.assertEqual(assess(self.claim,[self.neg])["status"],"reported_challenge")
    def test_conflict_not_majority_vote(self):
        duplicate=source("laboratorium-a","logg:3",self.pos["text"])
        r=assess(self.claim,[self.pos,duplicate,self.neg])
        self.assertEqual(r["status"],"conflicting_observations")
        self.assertEqual(len(r["support_origins"]),1)
        self.assertFalse(r["truth_verified"])
    def test_hypotheses_not_evidence(self):
        h=source("lab-a","hyp:1","Hypotesen i forsok-a er at prøven er varm.")
        r=assess(self.claim,[h])
        self.assertEqual(r["status"],"insufficient_observations")
        self.assertEqual(len(r["hypotheses"]),1)
        self.assertEqual(r["observations"],[])
    def test_secondary_report_not_independent_observation(self):
        report=source("avis","artikkel","Rapporten fra forsok-a sier at prøven er varm.")
        r=assess(self.claim,[self.pos,report])
        self.assertEqual(len(r["support_origins"]),1)
        self.assertEqual(len(r["secondary_reports"]),1)
        self.assertFalse(r["independence_verified"])
    def test_different_scope_not_conflict(self):
        other=source("lab-b","logg","Observasjonen i forsok-b viser at prøven ikke er varm.")
        r=assess(self.claim,[self.pos,other])
        self.assertEqual(r["status"],"reported_support")
        self.assertEqual(r["out_of_scope_statements"],1)
    def test_unknown_text_blocks_unqualified_result(self):
        unknown=source("lab-b","logg","Kanskje prøven er varm.")
        r=assess(self.claim,[self.pos,unknown])
        self.assertEqual(r["status"],"incomplete_review")
        self.assertEqual(len(r["unsupported_sources"]),1)
    def test_full_source_rejected_on_mixed_unknown_text(self):
        mixed=source("lab-a","logg",self.pos["text"]+" Dette er usikkert.")
        r=assess(self.claim,[mixed])
        self.assertEqual(r["status"],"incomplete_review")
        self.assertEqual(r["observations"],[])
    def test_spans_and_replay(self):
        r=assess(self.claim,[self.pos,self.neg])
        by_id={x["id"]:x for x in (self.pos,self.neg)}
        for e in r["observations"]:
            self.assertEqual(by_id[e["source_id"]]["text"][e["start"]:e["end"]],e["quote"])
        self.assertTrue(verify(self.claim,[self.pos,self.neg],r))
        altered=deepcopy(r)
        altered["observations"][0]["quote"]="Fabricated"
        with self.assertRaises(ValueError):
            verify(self.claim,[self.pos,self.neg],altered)
    def test_changed_source_identity_rejected(self):
        changed=deepcopy(self.pos)
        changed["text"]=self.neg["text"]
        with self.assertRaises(ValueError):
            assess(self.claim,[changed])
    def test_duplicate_or_revised_locator_rejected(self):
        with self.assertRaises(ValueError):
            assess(self.claim,[self.pos,self.pos])
        with self.assertRaises(ValueError):
            assess(self.claim,[self.pos,source(self.pos["origin"],self.pos["locator"],self.neg["text"])])
    def test_within_origin_conflict(self):
        neg=source(self.pos["origin"],"logg:2",self.neg["text"])
        r=assess(self.claim,[self.pos,neg])
        self.assertEqual(r["within_origin_conflicts"],[self.pos["origin"]])
    def test_append_only_revision(self):
        before=assess(self.claim,[self.pos])
        after=compare(self.claim,[self.pos],[self.pos,self.neg],before)
        self.assertEqual(after["previous_status"],"reported_support")
        self.assertEqual(after["current_status"],"conflicting_observations")
        self.assertTrue(after["revision_proposed"])
        self.assertFalse(after["canonical_write"])
        with self.assertRaises(ValueError):
            compare(self.claim,[self.pos],[self.neg],before)
    def test_empty_inventory_and_summary(self):
        r=assess(self.claim,[])
        self.assertEqual(summary(r)["status"],"insufficient_observations")
        self.assertEqual(summary(r)["observations"],0)

if __name__=="__main__":
    unittest.main()

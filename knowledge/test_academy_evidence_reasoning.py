import unittest
from copy import deepcopy
from academy_evidence_reasoning import source,claim,assess,verify,compare,summary,project_claims,compare_source_claims

class EvidenceReasoningTests(unittest.TestCase):
    def setUp(self):
        self.claim=claim("forsok-a","prøven","varm")
        self.pos=source("laboratorium-a","logg:1","Observasjonen i forsok-a viser at prøven er varm.")
        self.neg=source("laboratorium-b","logg:2","Observasjonen i forsok-a viser at prøven ikke er varm.")
    def test_normalized_claim_projection_uses_exact_anchors(self):
        p=project_claims(self.neg)[0]
        self.assertEqual((p["subject_entity_or_concept"],p["predicate"],p["object_entity_or_concept"]),
                         ("prøven","er","varm"))
        self.assertEqual((p["scope"],p["polarity"],p["modality"]),("forsok-a","negative","reported_observation"))
        self.assertEqual(p["proposition"],"prøven er ikke varm")
        e=p["evidence_anchors"][0]
        self.assertEqual(p["evidence_anchor_ids"],[e["id"]])
        self.assertEqual(self.neg["text"][e["start"]:e["end"]],e["quote"])
        self.assertFalse(p["canonical_labels_verified"] or p["truth_verified"] or p["canonical_write"])
        self.assertEqual(project_claims(self.neg),[p])

    def test_claim_comparison_same_target_not_truth(self):
        r=compare_source_claims(self.pos,self.neg)
        self.assertEqual(r["status"],"opposed_reported_observations")
        self.assertEqual(r["differing_fields"],["polarity"])
        self.assertFalse(r["contradiction_verified"] or r["independence_verified"])
        self.assertTrue(verify(self.claim,[self.pos,self.neg],r["assessment"]))
        same=source("lab-c","logg:9",self.pos["text"]+" ")
        self.assertEqual(compare_source_claims(self.pos,same)["status"],"same_recorded_proposition")

    def test_distinct_scope_subject_and_property(self):
        cases=(("Observasjonen i forsok-b viser at prøven ikke er varm.","different_scope","scope"),
               ("Observasjonen i forsok-a viser at væsken ikke er varm.","different_claim","subject_entity_or_concept"),
               ("Observasjonen i forsok-a viser at prøven ikke er våt.","different_claim","object_entity_or_concept"))
        for phrase,relation,field in cases:
            with self.subTest(phrase=phrase):
                r=compare_source_claims(self.pos,source("lab-c","logg:9",phrase))
                self.assertEqual(r["status"],relation)
                self.assertIn(field,r["differing_fields"])
                self.assertNotIn("assessment",r)

    def test_modality_never_becomes_observation(self):
        h=source("lab-c","hyp:1","Hypotesen i forsok-a er at prøven ikke er varm.")
        report=source("avis","sak:1","Rapporten fra forsok-a sier at prøven ikke er varm.")
        for x in (h,report):
            r=compare_source_claims(self.pos,x)
            self.assertEqual(r["status"],"different_epistemic_status")
            self.assertNotIn("assessment",r)
        h2=source("lab-c","hyp:2","Hypotesen i forsok-a er at prøven er varm.")
        self.assertEqual(compare_source_claims(h,h2)["status"],"unverified_claims")

    def test_comparison_rejects_ambiguity_duplicates_and_tampering(self):
        self.assertEqual(compare_source_claims(self.pos,self.pos)["status"],"same_source")
        same=source("lab-c","repr:1",self.pos["text"])
        self.assertEqual(compare_source_claims(self.pos,same)["status"],"same_source_text")
        unknown=source("lab-c","unk:1","Prøven ble muligens varm.")
        self.assertEqual(compare_source_claims(self.pos,unknown)["status"],"unsupported_source")
        multi=source("lab-c","multi:1",self.pos["text"]+" "+self.neg["text"])
        self.assertEqual(compare_source_claims(self.pos,multi)["status"],"ambiguous_claim_inventory")
        changed=deepcopy(self.pos)
        changed["text"]=self.neg["text"]
        with self.assertRaises(ValueError):
            compare_source_claims(self.neg,changed)
        changed=source(self.pos["origin"],self.pos["locator"],self.neg["text"])
        with self.assertRaises(ValueError):
            compare_source_claims(self.pos,changed)

    def test_explicit_target_in_multi_claim_documents(self):
        left=source("lab-a","d:1","Observasjonen i forsok-a viser at prøven er varm. "
                    "Observasjonen i forsok-a viser at vannet er rent.")
        right=source("lab-b","d:2","Observasjonen i forsok-a viser at vannet ikke er rent. "
                     "Observasjonen i forsok-a viser at prøven er varm.")
        self.assertEqual(compare_source_claims(left,right)["status"],"ambiguous_claim_inventory")
        for target,expected in ((self.claim,"same_recorded_proposition"),
                                (claim("forsok-a","vannet","rent"),"opposed_reported_observations")):
            r=compare_source_claims(left,right,target=target)
            self.assertEqual(r["status"],expected)
            self.assertEqual(r["selected_claim"],target)
            self.assertEqual(r["out_of_target_claim_counts"],[1,1])
            self.assertTrue(verify(target,[left,right],r["assessment"]))
            for projection,src in zip(r["claims"],(left,right)):
                e=projection["evidence_anchors"][0]
                self.assertEqual(src["text"][e["start"]:e["end"]],e["quote"])
                self.assertEqual(e["source_id"],src["id"])
            self.assertFalse(r["truth_verified"] or r["contradiction_verified"] or r["canonical_write"])

    def test_target_does_not_align_different_scope_or_property(self):
        for label in ("Observasjonen i forsok-b viser at prøven ikke er varm.",
                      "Observasjonen i forsok-a viser at væsken ikke er varm.",
                      "Observasjonen i forsok-a viser at prøven ikke er våt."):
            right=source("lab-b","d:1",label+" Observasjonen i forsok-a viser at glasset er rent.")
            result=compare_source_claims(self.pos,right,target=self.claim)
            self.assertEqual(result["status"],"target_not_present_in_both_sources")
            self.assertNotIn("assessment",result)

    def test_explicit_target_never_guesses_between_multiple_target_statements(self):
        for extra in (self.neg["text"],self.pos["text"],
                      "Hypotesen i forsok-a er at prøven ikke er varm."):
            multi=source("lab-c","d:1",self.pos["text"]+" "+extra)
            r=compare_source_claims(self.neg,multi,target=self.claim)
            self.assertEqual(r["status"],"ambiguous_target_claim")
            self.assertNotIn("assessment",r)

    def test_explicit_target_preserves_modality_and_unknown_text(self):
        h=source("lab-b","d:1","Hypotesen i forsok-a er at prøven ikke er varm. "
                 "Observasjonen i forsok-a viser at glasset er rent.")
        self.assertEqual(compare_source_claims(self.pos,h,target=self.claim)["status"],
                         "different_epistemic_status")
        unclear=source("lab-b","d:2",self.neg["text"]+" Vi er usikre på målingen.")
        self.assertEqual(compare_source_claims(self.pos,unclear,target=self.claim)["status"],
                         "unsupported_source")
        with self.assertRaises(ValueError):
            compare_source_claims(self.pos,self.neg,target=dict(self.claim,unverified=True))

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

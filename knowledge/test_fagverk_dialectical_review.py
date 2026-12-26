import copy
import json
import unittest
from fagverk_dialectical_review import build_cases,prepare,summary,review_template,verify_decisions,DIMENSIONS
from private_review_stage import blob_id


class FagverkDialecticalReviewTests(unittest.TestCase):
    def setUp(self):
        self.doc=dict(claimIds=["claim1"],sections=[dict(id="s",title="Fiktivt fag",
            paragraphs=["En alternativ tolkning?","Fiktiv kildebelagt observasjon.","Forklaringen må revideres ved ny dokumentasjon."],
            paragraphTraceTypes=["analytical","claim_supported","analytical"],
            paragraphClaimIds=[[],["claim1"],[]])])
        self.raw=json.dumps(self.doc,ensure_ascii=False).encode()
        self.source=dict(adapter="fagverk",repository="Paradispartiet/History-Go",
                         revision="a"*40,path="data/fagverk/fixture.json",git_blob=blob_id(self.raw))
        self.packet=prepare([(self.raw,self.source)])

    def reviewed(self):
        review=review_template(self.packet)
        case=self.packet["cases"][0]
        row=review["decisions"][0]
        refs=[]
        for r in [case["analytical_passages"][0],case["factual_evidence_candidates"][0]]:
            refs.append(dict(key=r["key"],start=0,end=len(r["text"]),quote=r["text"],sha256=r["sha256"]))
        row.update(outcome="revise",reviewer="Fixture reviewer",rationale="Fiktiv begrunnelse",
                   synthesis="Ny hypotese",preserved="Observasjon",changed="Rekkevidde",
                   alternative="En annen forklaring",open_question="Hva mangler?",
                   uncertainty="Ikke verifisert",evidence=refs,ratings=dict.fromkeys(DIMENSIONS,2))
        return review

    def test_exact_sources_and_separate_lanes(self):
        c=self.packet["cases"][0]
        self.assertEqual([r["key"] for r in c["analytical_passages"]],["s:p1","s:p3"])
        self.assertEqual(c["factual_evidence_candidates"][0]["claim_ids"],["claim1"])
        r=summary(self.packet)
        self.assertEqual(r["analytical_passages"],2)
        self.assertEqual(r["signal_counts"],{"alternative":1,"question":1,"revision":1})
        self.assertFalse(r["canonical_write"])
        self.assertNotIn("Fiktiv kildebelagt",json.dumps(r))

    def test_blob_and_duplicate_sources(self):
        with self.assertRaises(ValueError):
            build_cases(self.raw+b" ",self.source)
        with self.assertRaises(ValueError):
            prepare([(self.raw,self.source)]*2)

    def test_pending_and_reviewed_remain_unapproved(self):
        pending=verify_decisions(self.packet,review_template(self.packet))
        self.assertEqual(pending["ready_for_further_review"],0)
        reviewed=verify_decisions(self.packet,self.reviewed())
        self.assertEqual(reviewed["ready_for_further_review"],1)
        self.assertEqual(reviewed["training_approved"],0)
        self.assertFalse(reviewed["independent_quality_verified"])

    def test_bad_evidence_and_missing_anchor_rejected(self):
        for change in (lambda r:r["evidence"].pop(),lambda r:r["evidence"][0].update(quote="wrong"),
                       lambda r:r.update(changed=r["preserved"])):
            review=self.reviewed()
            change(review["decisions"][0])
            with self.assertRaises(ValueError):
                verify_decisions(self.packet,review)

    def test_low_fidelity_not_ready_and_changed_packet_rejected(self):
        review=self.reviewed()
        review["decisions"][0]["ratings"]["source_fidelity"]=1
        self.assertEqual(verify_decisions(self.packet,review)["ready_for_further_review"],0)
        modified=copy.deepcopy(self.packet)
        modified["cases"][0]["analytical_passages"][0]["text"]="Changed"
        with self.assertRaises(ValueError):
            verify_decisions(modified,review)


if __name__=="__main__":
    unittest.main()

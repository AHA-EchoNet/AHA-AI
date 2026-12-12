import unittest
from datetime import date
from academy_insight_handoff import make_handoff
from fagverk_dialectical_review import fingerprint
from test_fagverk_dialectical_review import FagverkDialecticalReviewTests

TODAY=date(2026,12,12)


class AcademyInsightHandoffTests(unittest.TestCase):
    def setUp(self):
        fixture=FagverkDialecticalReviewTests()
        fixture.setUp()
        self.packet=fixture.packet
        self.review=fixture.reviewed()
        self.permission=dict(worksheet_sha256=fingerprint(self.packet),
            review_sha256=fingerprint(self.review),case_id=self.packet["cases"][0]["id"],
            use="local_dialectical_review",reviewer="Fixture reviewer",basis="Synthetic test",
            evidence_url="https://example.invalid/permission",evidence_sha256="a"*64,
            reviewed_on=TODAY.isoformat(),valid_until="",local_review_allowed=True)

    def handoff(self):
        return make_handoff(self.packet,self.review,self.permission,today=TODAY)

    def test_exact_selected_paragraphs_and_no_training_rights(self):
        r=self.handoff()
        case=self.packet["cases"][0]
        self.assertEqual(r["prior"],case["analytical_passages"][0])
        self.assertEqual(r["incoming"],case["factual_evidence_candidates"][0])
        self.assertFalse(r["training_approved"])
        self.assertFalse(r["canonical_write"])
        self.assertFalse(r["truth_verified"])

    def test_permission_mismatch_and_expiry(self):
        original=dict(self.permission)
        for k,v in (("local_review_allowed",False),("use","training"),("valid_until","2026-12-11"),
                    ("review_sha256","0"*64),("evidence_url","http://example.invalid")):
            self.permission=dict(original,**{k:v})
            with self.assertRaises(ValueError):
                self.handoff()

    def test_low_fidelity_remains_blocked_even_with_permission(self):
        self.review["decisions"][0]["ratings"]["source_fidelity"]=1
        self.permission["review_sha256"]=fingerprint(self.review)
        with self.assertRaisesRegex(ValueError,"quality below"):
            self.handoff()

    def test_changed_source_or_review_blocked(self):
        self.review["decisions"][0]["evidence"][0]["quote"]="Altered"
        self.permission["review_sha256"]=fingerprint(self.review)
        with self.assertRaises(ValueError):
            self.handoff()


if __name__=="__main__":
    unittest.main()

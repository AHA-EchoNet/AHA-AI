import copy
import json
import unittest
from academy_concept_dialectical import prepare, template, review, summary, DIMENSIONS
from pilot_quality_audit import digest

class ConceptDialecticalTests(unittest.TestCase):
    def setUp(self):
        self.text="Dannelse krevde kunnskap. Dannelse kunne også være et ideal."
        self.sheet=dict(format="aha-literature-review-worksheet-v1",archive_sha256="a"*64,
            works=[dict(path="fixture.xml",xml_sha256="b"*64,passages=[dict(risk="yellow",
            item=dict(source="literature",locator=["fixture.xml",1],text=self.text,
                      sha256=digest(self.text),group="fixture",split="validation"))])])
        self.packet=prepare(self.sheet)
        self.decisions=template(self.packet)
        self.case=next(c for c in self.packet["cases"] if c["edge"]["source"]=="formation-cultural"
                       and c["edge"]["target"]=="knowledge")
        self.row=next(r for r in self.decisions["decisions"] if r["case_id"]==self.case["id"])
    def evidence(self,start,end,role):
        r=self.packet["records"][0]
        return dict(record_id=r["id"],start=start,end=end,quote=self.text[start:end],
                    sha256=digest(self.text),role=role)
    def revision(self):
        cut=self.text.index(".")+1
        self.row.update(outcome="revise",reviewer="fixture reviewer",rationale="Compare both sentences",
            preserved="Connection to knowledge",changed="Not a sufficient condition",
            synthesis="Knowledge is one possible aspect of formation",alternative="Cultural ideal",
            scope="Constructed example only",uncertainty="Historical usage unknown",
            open_question="How did the author define the ideal?",
            ratings=dict.fromkeys(DIMENSIONS,1),
            evidence=[self.evidence(0,cut,"support"),self.evidence(cut+1,len(self.text),"challenge")])
    def test_cases_and_pending(self):
        self.assertEqual(len(self.packet["cases"]),28)
        self.assertEqual(summary(self.packet)["review_dimensions"],6)
        self.assertEqual(review(self.sheet,self.decisions)["outcomes"],{"pending":28})
    def test_revision_preserves_prior(self):
        self.revision()
        result=review(self.sheet,self.decisions)
        revision=result["revisions"][0]
        self.assertEqual(revision["prior_edge"],self.case["edge"])
        self.assertEqual(revision["preserved"],self.row["preserved"])
        self.assertFalse(revision["canonical_write"])
        self.assertFalse(revision["truth_verified"])
        self.assertEqual(result["training_approved"],0)
        self.assertEqual(result["outcomes"],{"pending":27,"revise":1})
    def test_missing_challenge(self):
        self.revision()
        self.row["evidence"].pop()
        with self.assertRaises(ValueError): review(self.sheet,self.decisions)
    def test_duplicate_span_and_invalid_quote(self):
        self.revision()
        old=copy.deepcopy(self.row["evidence"])
        self.row["evidence"][1]=dict(old[0],role="challenge")
        with self.assertRaises(ValueError): review(self.sheet,self.decisions)
        self.row["evidence"]=old
        self.row["evidence"][0]["quote"]="fabricated"
        with self.assertRaises(ValueError): review(self.sheet,self.decisions)
    def test_tampered_binding_and_source(self):
        self.decisions["packet_sha256"]="0"*64
        with self.assertRaises(ValueError): review(self.sheet,self.decisions)
        self.decisions=template(self.packet)
        self.sheet["works"][0]["passages"][0]["item"]["text"]="changed"
        with self.assertRaises(ValueError): review(self.sheet,self.decisions)
    def test_duplicate_case(self):
        self.decisions["decisions"][1]=copy.deepcopy(self.decisions["decisions"][0])
        with self.assertRaises(ValueError): review(self.sheet,self.decisions)
    def test_pending_cannot_be_promoted(self):
        self.row["rationale"]="injected"
        with self.assertRaises(ValueError): review(self.sheet,self.decisions)
    def test_revision_requires_distinction(self):
        self.revision()
        self.row["changed"]=self.row["preserved"]
        with self.assertRaises(ValueError): review(self.sheet,self.decisions)
    def test_review_without_anchors_remains_unresolved(self):
        row=next(r for r in self.decisions["decisions"] if r["case_id"]==next(
            c["id"] for c in self.packet["cases"] if not c["anchors"]))
        row.update(outcome="unresolved",reviewer="fixture",rationale="No source",
            alternative="Other reading",scope="Unknown",uncertainty="High",open_question="What source?",
            ratings=dict.fromkeys(DIMENSIONS,1))
        self.assertEqual(review(self.sheet,self.decisions)["outcomes"]["unresolved"],1)
        row["outcome"]="retain"
        with self.assertRaises(ValueError): review(self.sheet,self.decisions)
    def test_private_and_no_mutation(self):
        before=copy.deepcopy(self.sheet)
        packet=prepare(self.sheet)
        self.assertEqual(self.sheet,before)
        report=json.dumps(summary(packet))
        self.assertNotIn(self.text,report)
        self.assertNotIn("fixture.xml",report)
        self.assertFalse(packet["truth_verified"])
        self.assertTrue(all(a["role"]=="context_candidate_not_claim_evidence"
                            for c in packet["cases"] for a in c["anchors"]))
    def test_invalid_rating(self):
        self.revision()
        self.row["ratings"]["uncertainty"]=True
        with self.assertRaises(ValueError): review(self.sheet,self.decisions)

if __name__=="__main__":
    unittest.main()

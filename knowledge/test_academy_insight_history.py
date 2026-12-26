import copy
import json
import unittest
from academy_insight_history import empty,validate,append_review,compare,summary
import test_academy_concept_dialectical as fixture_module

class InsightHistoryTests(unittest.TestCase):
    def setUp(self):
        fixture=fixture_module.ConceptDialecticalTests()
        fixture.setUp()
        fixture.revision()
        self.sheet=fixture.sheet
        self.decisions=fixture.decisions
        self.case=fixture.case
        self.row=fixture.row

    def add(self,ledger):
        return append_review(ledger,self.sheet,self.decisions,expected_head=ledger["head"])

    def test_empty(self):
        self.assertTrue(validate(empty()))
        self.assertEqual(summary(empty())["proposals"],0)
        self.assertEqual(compare(empty(),["knowledge"])["matches"],[])

    def test_append_preserves_evidence_and_input(self):
        ledger=empty()
        before=copy.deepcopy(self.decisions)
        result=self.add(ledger)
        self.assertEqual(ledger,empty())
        self.assertEqual(self.decisions,before)
        entry=result["entries"][0]
        self.assertEqual(entry["evidence"],self.row["evidence"])
        self.assertEqual(entry["decision"],self.row)
        self.assertEqual(result["head"],entry["id"])
        self.assertFalse(entry["revision"]["truth_verified"])
        self.assertTrue(validate(result))

    def test_repeated_review_idempotent(self):
        result=self.add(empty())
        self.assertEqual(self.add(result),result)

    def test_revision_chain_keeps_prior(self):
        first=self.add(empty())
        self.row["synthesis"]="Second interpretation"
        second=self.add(first)
        self.assertEqual(second["entries"][0],first["entries"][0])
        self.assertEqual(second["entries"][1]["supersedes"],first["head"])
        self.assertEqual(second["entries"][1]["previous"],first["head"])
        self.assertEqual(summary(second)["superseded_proposals"],1)
        self.assertEqual(summary(second)["current_proposals"],1)
        self.assertEqual(len(compare(second,["knowledge"])["matches"]),1)
        self.assertEqual(len(compare(second,["knowledge"],include_superseded=True)["matches"]),2)

    def test_eight_prior_bound_and_recency(self):
        ledger=empty()
        for i in range(11):
            self.row["synthesis"]="Interpretation "+str(i)
            ledger=self.add(ledger)
        result=compare(ledger,["knowledge"],include_superseded=True)
        self.assertEqual(result["total_matches"],11)
        self.assertEqual([x["sequence"] for x in result["matches"]],list(range(11,3,-1)))
        self.assertFalse(result["automatic_synthesis"])

    def test_no_unrelated_results(self):
        ledger=self.add(empty())
        self.assertEqual(compare(ledger,["customer"])["matches"],[])
        self.assertEqual(compare(ledger,["knowledge","formation-cultural"])["matches"][0]["shared_concepts"],
                         ["formation-cultural","knowledge"])

    def test_stale_head(self):
        ledger=self.add(empty())
        with self.assertRaises(ValueError):
            append_review(ledger,self.sheet,self.decisions,expected_head=None)

    def test_mutation_detected(self):
        ledger=self.add(empty())
        for field,value in (("head","broken"),("truth_verified",True)):
            changed=copy.deepcopy(ledger)
            changed[field]=value
            with self.assertRaises(ValueError): validate(changed)
        changed=copy.deepcopy(ledger)
        changed["entries"][0]["revision"]["synthesis"]="rewritten"
        with self.assertRaises(ValueError): validate(changed)
        changed=copy.deepcopy(ledger)
        changed["entries"][0]["evidence"][0]["quote"]="fake"
        with self.assertRaises(ValueError): validate(changed)

    def test_unreviewed_cannot_append(self):
        self.row["evidence"].pop()
        with self.assertRaises(ValueError): self.add(empty())

    def test_query_bounds(self):
        for args in (dict(limit=9),dict(limit=True),dict(limit=0),dict(include_superseded=1)):
            with self.assertRaises(ValueError): compare(empty(),["knowledge"],**args)
        for concepts in ([],["unknown"],"knowledge"):
            with self.assertRaises(ValueError): compare(empty(),concepts)

    def test_public_summary_no_text(self):
        ledger=self.add(empty())
        report=json.dumps(summary(ledger))
        self.assertNotIn(self.row["synthesis"],report)
        self.assertNotIn(self.sheet["works"][0]["path"],report)

if __name__=="__main__":
    unittest.main()

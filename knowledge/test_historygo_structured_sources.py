import copy
import unittest
from historygo_quiz import quiz_source_resolution
import test_historygo_quiz_canonical as fixture

class StructuredSourceTests(unittest.TestCase):
    def setUp(self):
        self.sid="research_source_a"
        self.url="https://example.org/article#part-a"
        self.question={"source":[{"source_id":self.sid,"url":self.url,"locator":"section 2"}]}
        self.doc={"sources":[{"id":self.sid,"url":self.url}]}
        self.found={"ku_one":({"sources":[{"source_id":self.sid,"url":self.url}]},"registry")}
    def run_resolution(self,p=fixture.PATH):
        return quiz_source_resolution(self.question,self.doc,self.found,p,fixture.REV)
    def check_pending(self):
        x=self.run_resolution()
        self.assertEqual(x["status"],"pending")
        self.assertTrue(x["unresolved"])
        self.assertFalse(x["bindings"])
        self.assertFalse(x["factual_review_approved"] or x["training_approved"])
    def test_exact_three_way_match_and_preserved_locator(self):
        x=self.run_resolution()
        self.assertEqual(x["status"],"resolved_for_review")
        b=x["bindings"][0]
        self.assertEqual((b["upstream_source_id"],b["knowledge_unit_id"],b["exact_url"],b["question_source_locator"]),
                         (self.sid,"ku_one",self.url,"section 2"))
        for flag in ["source_retrieved","factual_review_approved","independence_verified","training_approved","upstream_source_id_is_global_identity"]:
            self.assertFalse(x[flag])
    def test_local_url_mismatch(self):
        self.doc["sources"][0]["url"]="https://example.org/article#part-b"
        self.check_pending()
    def test_canonical_url_mismatch(self):
        self.found["ku_one"][0]["sources"][0]["url"]="https://example.org/other"
        self.check_pending()
    def test_missing_question_url(self):
        del self.question["source"][0]["url"]
        self.check_pending()
    def test_missing_canonical_url(self):
        del self.found["ku_one"][0]["sources"][0]["url"]
        self.check_pending()
    def test_invalid_question_url(self):
        self.question["source"][0]["url"]="https://user:password@example.org/article"
        self.check_pending()
    def test_duplicate_local_source_id(self):
        self.doc["sources"].append(copy.deepcopy(self.doc["sources"][0]))
        self.check_pending()
    def test_duplicate_question_source_id(self):
        self.question["source"].append(copy.deepcopy(self.question["source"][0]))
        self.check_pending()
    def test_duplicate_canonical_id_in_same_unit(self):
        self.found["ku_one"][0]["sources"].append(copy.deepcopy(self.found["ku_one"][0]["sources"][0]))
        self.check_pending()
    def test_same_url_different_canonical_id_not_inferred(self):
        self.found["ku_one"][0]["sources"][0]["source_id"]="different"
        self.check_pending()
    def test_missing_local_id(self):
        self.doc["sources"][0]["id"]="other"
        self.check_pending()
    def test_mixed_source_shape_is_rejected(self):
        self.question["source"].append("old_alias")
        self.check_pending()
    def test_invalid_locator(self):
        self.question["source"][0]["locator"]={"bad":"value"}
        self.check_pending()
    def test_same_source_two_units_consistent(self):
        self.found["ku_two"]=copy.deepcopy(self.found["ku_one"])
        x=self.run_resolution()
        self.assertEqual(x["status"],"resolved_for_review")
        self.assertEqual({b["knowledge_unit_id"] for b in x["bindings"]},{"ku_one","ku_two"})
    def test_same_source_two_units_disagree(self):
        self.found["ku_two"]=copy.deepcopy(self.found["ku_one"])
        self.found["ku_two"][0]["sources"][0]["url"]="https://example.org/other"
        self.check_pending()
    def test_path_and_url_hashes_independent(self):
        a=self.run_resolution()["bindings"][0]
        b=self.run_resolution("data/quiz/musikk/other.json")["bindings"][0]
        self.assertEqual(a["exact_url_sha256"],b["exact_url_sha256"])
        self.assertNotEqual(a["scoped_binding_sha256"],b["scoped_binding_sha256"])
    def test_integrated_snapshot_keeps_review_gate(self):
        f=fixture.CanonicalQuizPreflightTests();f.setUp();self.addCleanup(f.tmp.cleanup)
        f.quiz["sets"][0]["questions"][0]["source"]=self.question["source"]
        f.quiz["sources"]=self.doc["sources"]
        f.by["units"][0]["sources"]=[{"source_id":self.sid,"url":self.url}]
        result=f.prepare(f.snapshot())
        q=result["questions"]["local-1"]
        self.assertEqual(q["canonical_identity"]["source_resolution_review"]["status"],"resolved_for_review")
        self.assertFalse(q["training_approved"] or q["redistribution_approved"])

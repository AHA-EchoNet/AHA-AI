"""Review-only cross-chapter psychology article intake."""
import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from historygo_text import (PSYCHOLOGY_ARTICLE_SCHEMA, PSYCHOLOGY_CHAPTER_BY_DOMAIN,
                            psychology_article_pending, export)
from source_review import prepare, approved_export, batch_local_retrieval

REV="a"*40
REPO="Paradispartiet/History-Go"
PATH="data/fagverk/psykologi/emneartikler/em_psy_test.json"

def raw(x): return json.dumps(x,ensure_ascii=False).encode()

def fixture():
    domains=list(PSYCHOLOGY_CHAPTER_BY_DOMAIN)
    chapters=list(PSYCHOLOGY_CHAPTER_BY_DOMAIN.values())
    ledgers={}
    for i,chapter in enumerate(chapters):
        source={"id":"common","url":"https://example.org/research","label":"Test source",
                "title":"Research","publisher":"Test publisher","type":"scholarly_reference",
                "source_location":f"Chapter {i+1}"}
        ledgers[chapter]={"schema":"history_go_fagverk_chapter_claims_v1","subject_id":"psykologi",
            "chapter_id":chapter,"sources":[source],"claims":[{"id":f"claim-{i}","claim":f"Original test claim {i}","source_ids":["common"]}]}
    article={"schema":PSYCHOLOGY_ARTICLE_SCHEMA,"subject_id":"psykologi","domain_id":domains[0],
             "emne_id":"em_psy_test","title":"Testemne","article_status":"complete",
             "claim_ids":["claim-0","claim-1","claim-2"],"source_ids":["common"],
             "definition":"Unbound definition test", "background":["Unbound background"],
             "methods":[],"boundaries_and_disagreements":[],"learning_outcomes":[],"key_questions":[],
             "theories_and_findings":[{"content":"Original context", "claim_ids":["claim-1"],"source_ids":["common"]}],
             "models_or_researchers":[{"role":"Original model explanation", "claim_ids":["claim-0"],"source_ids":["common"]}],
             "examples":[{"analysis":"Fictional learning scenario", "case_status":"analytical_teaching_scenario",
                          "claim_ids":["claim-2"],"source_ids":["common"]}]}
    return article, ledgers, chapters

class PsychologyArticleReviewTests(unittest.TestCase):
    def setUp(self):
        self.article,self.ledgers,self.chapters=fixture()

    def review(self, **kwargs):
        return prepare(raw(self.article),"fagverk",REPO,REV,PATH,
                       psychology_claim_ledgers={k:raw(v) for k,v in self.ledgers.items()},**kwargs)

    def test_cross_chapter_preserves_original_owner_and_location(self):
        result=self.review()
        descriptor=result["psychology_article_review"]
        self.assertEqual(descriptor["global_claim_count"],6)
        self.assertEqual(descriptor["global_source_count"],1)
        self.assertEqual(descriptor["cross_chapter_claim_count"],2)
        r=result["records"]["claim-1"]
        self.assertEqual(r["source_claim_owner_chapter"],self.chapters[1])
        self.assertEqual(r["pending_claim_sources"][0]["sources"][0]["source_location"],"Chapter 2")
        self.assertEqual(r["candidate_trace"]["article_sections"][0]["field"],"theories_and_findings")
        self.assertEqual(r["candidate_trace"]["article_sections"][0]["text_sha256"],hashlib.sha256(b"Original context").hexdigest())
        self.assertTrue(descriptor["review_only"])
        for flag in ("training_allowed","local_retrieval_allowed","canonical_write"): self.assertIs(descriptor[flag],False)
        self.assertIs(r["training_approved"],False)

    def test_fictional_examples_and_unbound_prose_held(self):
        result=self.review()
        self.assertEqual(result["psychology_article_review"]["analytical_cases_held"],1)
        r=result["records"]["claim-2"]
        self.assertEqual(r["candidate_trace"]["article_sections"],[])
        self.assertIn("no_explicit_prose_binding",r["pending_claim_sources"][0]["issues"])
        self.assertNotIn("Fictional learning scenario",json.dumps(result))
        self.assertNotIn("Unbound definition test",json.dumps(result))

    def test_canonical_identity_uses_same_locked_snapshot_and_never_allocates(self):
        snapshot={"revision":REV,"lock_sha256":"b"*64,"registry_count":6,"unit_count":2,
            "index":{"ku_psykologi_exact":({"subject_id":"psykologi","canonical_claim":"Original test claim 1","status":"draft"},"knowledge_units.generated.json"),
                     "ku_psykologi_other":({"subject_id":"psykologi","canonical_claim":"Different fact","status":"reviewed"},"knowledge_units.generated.json")}}
        result=self.review(canonical_snapshot=snapshot)
        self.assertEqual(result["psychology_article_review"]["canonical_snapshot"]["unit_count"],2)
        exact=result["records"]["claim-1"]["canonical_identity_preflight"]
        self.assertEqual(exact["status"],"exact_existing_claim_candidates")
        self.assertEqual(exact["existing_matches"][0]["upstream_status"],"draft")
        self.assertEqual(exact["existing_matches"][0]["knowledge_unit_id"],"ku_psykologi_exact")
        self.assertIs(exact["approved"],False)
        self.assertIs(exact["canonical_id_allocated"],False)
        self.assertEqual(result["records"]["claim-2"]["canonical_identity_preflight"]["status"],"no_exact_existing_claim")

    def test_different_snapshot_revision_rejected(self):
        with self.assertRaisesRegex(ValueError,"snapshot revision mismatch"):
            self.review(canonical_snapshot={"revision":"c"*40})

    def test_all_six_ledgers_required(self):
        del self.ledgers[self.chapters[-1]]
        with self.assertRaisesRegex(ValueError,"all six"):self.review()

    def test_ledger_identity_mismatch_rejected(self):
        self.ledgers[self.chapters[1]]["chapter_id"]=self.chapters[0]
        with self.assertRaisesRegex(ValueError,"identity mismatch"):self.review()

    def test_claim_collision_across_chapters_rejected(self):
        self.ledgers[self.chapters[1]]["claims"][0]["id"]="claim-0"
        with self.assertRaisesRegex(ValueError,"Duplicate psychology claim"):self.review()

    def test_conflicting_source_id_rejected(self):
        self.ledgers[self.chapters[1]]["sources"][0]["url"]="https://example.org/different"
        with self.assertRaisesRegex(ValueError,"ID conflict"):self.review()

    def test_article_reference_outside_global_scope_rejected(self):
        self.article["claim_ids"].append("unknown")
        with self.assertRaisesRegex(ValueError,"Unresolved"):self.review()

    def test_section_reference_outside_article_rejected(self):
        self.article["theories_and_findings"][0]["claim_ids"]=["claim-5"]
        with self.assertRaisesRegex(ValueError,"escapes article scope"):self.review()

    def test_missing_owner_source_rejected(self):
        self.ledgers[self.chapters[1]]["claims"][0]["source_ids"]=["not-in-owner"]
        with self.assertRaisesRegex(ValueError,"missing its owner source"):self.review()

    def test_internal_source_is_not_factual_evidence(self):
        for chapter in self.chapters:
            s=self.ledgers[chapter]["sources"][0]
            s.update(url="data/places/psykologi/test.json",type="internal_place_record")
        r=self.review()["records"]["claim-1"]["pending_claim_sources"][0]
        self.assertEqual(r["sources"],[])
        self.assertIn({"source_id":"common","reason":"internal_place_reference_requires_review","repository_path":"data/places/psykologi/test.json"},r["issues"])

    def test_article_cannot_masquerade_as_other_path(self):
        with self.assertRaisesRegex(ValueError,"canonical path"):
            prepare(raw(self.article),"fagverk",REPO,REV,"data/fagverk/psykologi/fake.json")

    def test_unrelated_registry_rejected(self):
        with self.assertRaisesRegex(ValueError,"only its six"):
            self.review(registry_raw=b"{}")

    def test_no_training_or_local_export_even_if_approval_flags_manually_changed(self):
        result=self.review()
        for r in result["records"].values():
            r.update(training_approved=True,redistribution_approved=True,public_content=True,
                     local_retrieval_approved=True,canonical_fact_ids=["forged"],
                     group_id="forged",rights="forged",reviewer="forged")
        with self.assertRaisesRegex(ValueError,"no corpus import"):approved_export(raw(self.article),result)
        with self.assertRaisesRegex(ValueError,"not an approved corpus"):export(raw(self.article),result,local_retrieval=True)
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/"source.json";source.write_bytes(raw(self.article))
            review=Path(d)/"review.json";review.write_bytes(raw(result))
            with self.assertRaisesRegex(ValueError,"cannot activate local retrieval"):
                batch_local_retrieval([(source,review)],Path(d)/"out")

    def test_path_false_schema_rejected(self):
        self.article["schema"]="other"
        with self.assertRaisesRegex(ValueError,"identity or status"):self.review()

if __name__=="__main__":unittest.main()

import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import historygo_text
import source_review

def raw(x):
    return json.dumps(x,ensure_ascii=False).encode("utf-8")

class ReligionArticleReviewTests(unittest.TestCase):
    def setUp(self):
        self.rev="a"*40
        self.path="data/fagverk/religion/emneartikler/eksempel.json"
        self.registry_path="data/fagverk/religion/eksempel-omrade/claims.json"
        self.article={"schema":historygo_text.RELIGION_ARTICLE_SCHEMA,"subject_id":"religion",
            "area_id":"theory_method","topic_id":"eksempel","title":"Konstruert emne","article_status":"complete",
            "source_ids":["src1"],"claim_ids":["c1","c2"],"editorial_review":{"status":"approved"},
            "theories_researchers_and_findings":[{"title":"Et fiktivt eksempel","content":"En opprinnelig illustrasjon.",
                "claim_ids":["c1"],"source_ids":["src1"]}],
            "documented_cases_or_teaching_scenarios":[{"title":"Tenkt situasjon","analysis":"Dette er et hypotetisk scenario.",
                "case_status":"analytical_teaching_scenario","claim_ids":["c2"],"source_ids":["src1"]}],
            "definition":"En konstruert definisjon uten egen seksjonsbinding."}
        self.ledger={"schema":"history_go_religion_topic_claims_v1","subject_id":"religion","area_id":"theory_method",
            "sources":[{"id":"src1","url":"https://example.org/fiction","title":"Oppdiktet kilde","author":"Eksempel",
                        "publisher":"Eksempel","type":"fiction","source_location":"Konstruert test"}],
            "claims":[{"id":"c1","topic_id":"eksempel","claim":"En konstruert påstand.","source_ids":["src1"]},
                      {"id":"c2","topic_id":"eksempel","claim":"Et annet konstruert utsagn.","source_ids":["src1"]}]}
        self.registry={"schema":"history_go_religion_source_registry_v1","subject_id":"religion",
                       "source_documents":[self.registry_path]}
    def prepare(self,article=None,ledger=None,registry=None,**kwargs):
        return source_review.prepare(raw(self.article if article is None else article),"fagverk",
            "Paradispartiet/History-Go",kwargs.get("revision",self.rev),kwargs.get("path",self.path),
            raw(self.ledger if ledger is None else ledger),raw(self.registry if registry is None else registry),
            registry_path=kwargs.get("registry_path",self.registry_path))
    def test_metadata_and_scopes_only(self):
        review=self.prepare();desc=review["religion_article_review"]
        self.assertEqual(desc["claim_count"],2)
        self.assertEqual(desc["area_ledger"]["sha256"],hashlib.sha256(raw(self.ledger)).hexdigest())
        self.assertEqual(desc["area_ledger"]["path"],self.registry_path)
        self.assertEqual(review["excluded_candidates"],1)
        self.assertEqual(review["records"]["c1"]["candidate_trace"]["article_sections"][0]["field"],"theories_researchers_and_findings")
        self.assertEqual(review["records"]["c2"]["candidate_trace"]["article_sections"],[])
        self.assertTrue(all(not v["training_approved"] and not v["public_content"] and not v["canonical_fact_ids"] for v in review["records"].values()))
        self.assertNotIn("En opprinnelig illustrasjon.",json.dumps(review,ensure_ascii=False))
        self.assertNotIn("En konstruert påstand.",json.dumps(review,ensure_ascii=False))
        self.assertNotIn("En konstruert definisjon",json.dumps(review,ensure_ascii=False))
    def test_foreign_area_claim_source_and_path_are_rejected(self):
        bad=copy.deepcopy(self.ledger);bad["area_id"]="other"
        with self.assertRaisesRegex(ValueError,"identity mismatch"):self.prepare(ledger=bad)
        bad=copy.deepcopy(self.ledger);bad["claims"][0]["topic_id"]="other"
        with self.assertRaisesRegex(ValueError,"scope mismatch"):self.prepare(ledger=bad)
        bad=copy.deepcopy(self.ledger);bad["claims"][0]["source_ids"]=["missing"]
        with self.assertRaisesRegex(ValueError,"escapes article source scope"):self.prepare(ledger=bad)
        with self.assertRaisesRegex(ValueError,"not listed"):self.prepare(registry_path="data/fagverk/religion/other/claims.json")
        with self.assertRaisesRegex(ValueError,"identity mismatch"):self.prepare(path="data/fagverk/religion/emneartikler/other.json")
        with self.assertRaisesRegex(ValueError,"Pin a full commit SHA"):self.prepare(revision="main")
    def test_unsafe_urls_and_hypothetical_case_not_retained(self):
        bad=copy.deepcopy(self.ledger);bad["sources"][0]["url"]="https://user:secret@example.org"
        with self.assertRaisesRegex(ValueError,"Unsafe"):self.prepare(ledger=bad)
        bad=copy.deepcopy(self.article);bad["documented_cases_or_teaching_scenarios"][0]["case_status"]="unspecified"
        with self.assertRaisesRegex(ValueError,"Unmarked"):self.prepare(article=bad)
    def test_forged_approvals_cannot_export_or_activate(self):
        review=self.prepare()
        for record in review["records"].values():
            record.update(training_approved=True,redistribution_approved=True,public_content=True,local_retrieval_approved=True)
        with self.assertRaisesRegex(ValueError,"Religion article review"):
            source_review.approved_export(raw(self.article),review,raw(self.ledger))
        with self.assertRaisesRegex(ValueError,"Religion article inventory"):
            historygo_text.export(raw(self.article),review,raw(self.ledger),local_retrieval=True,source_registry_raw=raw(self.registry))
        # Even stripping the review marker does not bypass the schema guard.
        review.pop("religion_article_review")
        with self.assertRaisesRegex(ValueError,"Religion article review"):
            source_review.approved_export(raw(self.article),review,raw(self.ledger))
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);a=d/"article.json";r=d/"review.json";a.write_bytes(raw(self.article));r.write_bytes(raw(review))
            with self.assertRaisesRegex(ValueError,"Religion article pending review"):
                source_review.batch_local_retrieval([(a,r)],d/"local")

if __name__=="__main__":unittest.main()

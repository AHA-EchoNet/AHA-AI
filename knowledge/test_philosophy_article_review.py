import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import historygo_text
import source_review


def raw(x):
    return json.dumps(x, ensure_ascii=False).encode("utf-8")


class PhilosophyArticleReviewTests(unittest.TestCase):
    def setUp(self):
        self.rev="a"*40
        self.aid="em_filosofi_fixture"
        self.path="data/fagverk/filosofi/articles/"+self.aid+".json"
        self.cid=self.aid+"_claim_problem"
        self.article={"schema":historygo_text.PHILOSOPHY_ARTICLE_SCHEMA,"subject_id":"filosofi",
                      "id":self.aid,"title":"Fictional teaching fixture","domain_id":"fixture",
                      "editorial_quality":"university_depth_reviewed","source_ids":["s1"],
                      "canonical_definition":"Definition not independently reviewed",
                      "claims":[{"id":self.cid,"type":"problem_framing",
                                 "text":"A fictional disputed philosophical claim","source_ids":["s1"]}],
                      "sections":[{"id":"fixture","paragraphs":["Unbound private fixture prose"]}]}
        self.index={"schema":"history_go_fagverk_filosofi_article_registry_v1","subject_id":"filosofi",
                    "sources_file":historygo_text.PHILOSOPHY_SOURCE_REGISTRY,
                    "articles":[{"id":self.aid,"file":self.path,"title":self.article["title"],
                                 "domain_id":"fixture","editorial_quality":self.article["editorial_quality"],
                                 "source_ids":["s1"],"claim_count":1}],
                    "chapters":[{"id":"filosofi-fixture","primary_domain_id":"fixture",
                                 "article_ids":[self.aid],"emne_ids":[self.aid]}]}
        self.sources={"schema":"history_go_fagverk_filosofi_sources_v1","subject_id":"filosofi",
                      "sources":[{"id":"s1","url":"https://example.org/fixture","title":"Example",
                                  "publisher":"Example","kind":"illustration","access":"public",
                                  "use":"Fixture, not independently reviewed"}]}
    def prepare(self,article=None,index=None,sources=None,path=None,revision=None):
        return source_review.prepare(raw(self.article if article is None else article),"fagverk",
                "Paradispartiet/History-Go",revision or self.rev,path or self.path,
                raw(self.index if index is None else index),raw(self.sources if sources is None else sources))
    def test_metadata_preserves_claim_kind_but_excludes_unbound_prose(self):
        r=self.prepare()
        d=r["philosophy_article_review"];c=r["records"][self.cid]
        self.assertEqual(d["claim_count"],1)
        self.assertEqual(d["paragraphs_held_without_explicit_claim_binding"],1)
        self.assertEqual(r["excluded_candidates"],2)
        self.assertEqual(d["article_index"]["sha256"],hashlib.sha256(raw(self.index)).hexdigest())
        self.assertTrue(d["all_claims_share_one_source_bundle"])
        self.assertEqual(c["claim_type"],"problem_framing")
        self.assertEqual(c["candidate_trace"]["paragraph_bindings"],[])
        self.assertEqual(c["candidate_trace"]["claim_sha256"],hashlib.sha256(self.article["claims"][0]["text"].encode()).hexdigest())
        self.assertIn("claim_specific_locator_required",c["pending_claim_sources"][0]["issues"])
        self.assertFalse(c["training_approved"]);self.assertFalse(c["public_content"])
        self.assertEqual(c["canonical_fact_ids"],[])
        for t in ("A fictional disputed philosophical claim","Unbound private fixture prose","Definition not independently reviewed"):
            self.assertNotIn(t,json.dumps(r))
    def test_foreign_article_or_chapter_or_index_rejected(self):
        with self.assertRaisesRegex(ValueError,"not in pinned index"):self.prepare(path=self.path.replace("fixture","other"))
        b=copy.deepcopy(self.index);b["chapters"][0]["primary_domain_id"]="other"
        with self.assertRaisesRegex(ValueError,"ownership mismatch"):self.prepare(index=b)
        b=copy.deepcopy(self.index);b["articles"][0]["claim_count"]=2
        with self.assertRaisesRegex(ValueError,"claim count mismatch"):self.prepare(index=b)
        b=copy.deepcopy(self.index);b["articles"].append(b["articles"][0])
        with self.assertRaisesRegex(ValueError,"Invalid Philosophy articles IDs"):self.prepare(index=b)
    def test_claim_and_source_scope_rejected(self):
        b=copy.deepcopy(self.article);b["claims"][0]["id"]="other_claim_problem"
        with self.assertRaisesRegex(ValueError,"ownership or type mismatch"):self.prepare(article=b)
        b=copy.deepcopy(self.article);b["claims"][0]["source_ids"]=["other"]
        with self.assertRaisesRegex(ValueError,"escapes article source scope"):self.prepare(article=b)
        b=copy.deepcopy(self.sources);b["sources"][0]["url"]="https://u:password@example.org/fixture"
        with self.assertRaisesRegex(ValueError,"Unsafe Philosophy source"):self.prepare(sources=b)
        b=copy.deepcopy(self.article);b["source_ids"]=["s1","other"]
        with self.assertRaisesRegex(ValueError,"source scope mismatch"):self.prepare(article=b)
    def test_chapter_alignment_reports_actual_id_discrepancy_without_alias(self):
        self.index["chapters"][0]["file"]="data/fagverk/filosofi/chapters/filosofi-fixture.json"
        obsolete=self.aid+"_claim_method"
        chapter={"schema":"history_go_fagverk_filosofi_chapter_v1","subject_id":"filosofi",
                 "id":"filosofi-fixture","domain_id":"fixture",
                 "article_ids":[self.aid],"emne_ids":[self.aid],"claim_ids":[obsolete]}
        def prepare():
            return source_review.prepare(raw(self.article),"fagverk","Paradispartiet/History-Go",self.rev,self.path,
                raw(self.index),raw(self.sources),chapter_descriptor_raw=raw(chapter))
        review=prepare();d=review["philosophy_article_review"]["area_claim_alignment"]
        self.assertEqual(d["status"],"discrepancy_pending_resolution")
        self.assertEqual(d["article_only_claim_ids"],[self.cid])
        self.assertEqual(d["chapter_only_claim_ids"],[obsolete])
        self.assertFalse(d["alias_allocated"])
        self.assertIn("chapter_claim_reference_mismatch",review["records"][self.cid]["pending_claim_sources"][0]["issues"])
        chapter["claim_ids"]=[self.cid]
        self.assertEqual(prepare()["philosophy_article_review"]["area_claim_alignment"]["status"],"exact_id_alignment")
        chapter["article_ids"]=["foreign"]
        with self.assertRaisesRegex(ValueError,"chapter descriptor identity mismatch"):prepare()

    def test_no_import_even_if_flags_forged_or_descriptor_removed(self):
        r=self.prepare()
        for c in r["records"].values():
            c.update(training_approved=True,redistribution_approved=True,public_content=True,local_retrieval_approved=True)
        for review in (r,{k:v for k,v in r.items() if k!="philosophy_article_review"}):
            with self.assertRaisesRegex(ValueError,"Philosophy article review"):
                source_review.approved_export(raw(self.article),review,raw(self.index))
            with self.assertRaisesRegex(ValueError,"Philosophy article inventory"):
                historygo_text.export(raw(self.article),review,raw(self.index),local_retrieval=True,source_registry_raw=raw(self.sources))
            with tempfile.TemporaryDirectory() as where:
                d=Path(where);a=d/"a.json";b=d/"b.json";a.write_bytes(raw(self.article));b.write_bytes(raw(review))
                with self.assertRaisesRegex(ValueError,"Philosophy article pending review"):
                    source_review.batch_local_retrieval([(a,b)],d/"local")

if __name__=="__main__":
    unittest.main()

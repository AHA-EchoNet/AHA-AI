"""Film & TV Fagverket: preserve authentic chapter-local claim ownership."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import historygo_text as ht
import source_review as sr

def raw(x): return json.dumps(x, ensure_ascii=False).encode()

class FilmModuleReviewTests(unittest.TestCase):
    def setUp(self):
        self.cid="audiovisuell-form-og-sansing"
        self.topic="em_film_tv_test"
        self.path=ht.FILM_ROOT+self.cid+"/01-fixture.json"
        self.chapter={"schema":"history_go_fagverk_chapter_v1","subject_id":"film_tv","id":self.cid,
                      "primary_domain_id":"film_domain","emne_ids":[self.topic],"moduleFiles":[self.path],
                      "claimsFile":ht.FILM_ROOT+self.cid+"/claims.json"}
        self.module={"id":"fixture","sections":[{"id":"section","title":"Original educational heading",
                      "emne_ids":[self.topic],"paragraphs":["Fictional original prose, not approved."],
                      "paragraphClaimIds":[["c1"]]}]}
        self.ledger={"schema":"history_go_fagverk_chapter_claims_v1","subject_id":"film_tv","chapter_id":self.cid,
                     "sourceBriefFile":"data/fag/TV_og_Film/fixture.json",
                     "claims":[{"id":"c1","claim":"Fictional original claim, not approved.","source_ids":["s1"],
                                "status":"verified","plan_resolution":"verified_as_planned","used_in":["section"]}],
                     "sources":[{"id":"s1","url":"https://example.org/fixture","label":"Fixture source",
                                 "publisher":"Fixture","type":"fixture","source_location":"section 1"}]}
        self.owner={"id":self.cid,"file":ht.FILM_ROOT+self.cid+".json",
                     "claimsFile":self.chapter["claimsFile"],"primary_domain_id":"film_domain","emne_ids":[self.topic]}
        self.index={"schema":"history_go_fagverk_registry_v1","subjects":{"film_tv":{"chapters":[self.owner]}}}
    def prepare(self):
        return sr.prepare(raw(self.module),"fagverk","Paradispartiet/History-Go","a"*40,self.path,
                          raw(self.ledger),chapter_descriptor_raw=raw(self.chapter),academic_index_raw=raw(self.index))
    def move(self, cid):
        self.cid=cid; self.path=ht.FILM_ROOT+cid+"/01-fixture.json"
        self.chapter.update(id=cid,moduleFiles=[self.path],claimsFile=ht.FILM_ROOT+cid+"/claims.json")
        self.owner.update(id=cid,file=ht.FILM_ROOT+cid+".json",claimsFile=self.chapter["claimsFile"])
        self.ledger["chapter_id"]=cid
    def test_metadata_only(self):
        r=self.prepare();p=r["records"]["section:p1"];d=r["film_module_review"]
        self.assertEqual(d["paragraph_count"],1)
        self.assertEqual(p["source_topic_ids"],[self.topic])
        self.assertEqual(p["candidate_trace"]["source_claim_ids"],["c1"])
        self.assertEqual(p["pending_claim_sources"][0]["sources"][0]["source_location"],"section 1")
        self.assertNotIn(self.module["sections"][0]["paragraphs"][0],json.dumps(r))
        self.assertNotIn(self.ledger["claims"][0]["claim"],json.dumps(r))
        self.assertFalse(p["training_approved"]);self.assertFalse(d["canonical_write"])
    def test_anchor_has_no_invented_topics(self):
        self.move("kinoer-visningssteder-og-publikum")
        self.chapter["legacyAliasReaudit"]={"status":"complete"}
        self.module["sections"][0].pop("emne_ids")
        self.ledger["claims"][0].pop("plan_resolution")
        r=self.prepare()
        self.assertTrue(r["film_module_review"]["anchor_without_fabricated_topic_ids"])
        self.assertEqual(r["records"]["section:p1"]["source_topic_ids"],[])
    def test_scalar_only_in_known_chapters(self):
        self.module["sections"][0]["paragraphClaimIds"]=["c1"]
        with self.assertRaisesRegex(ValueError,"scalar"): self.prepare()
        self.move("arkiv-bevaring-tilgang-og-autentisitet")
        r=self.prepare()
        self.assertEqual(r["film_module_review"]["scalar_reference_count"],1)
        self.assertEqual(r["records"]["section:p1"]["candidate_trace"]["source_claim_ids"],["c1"])
    def test_missing_index_topic_binding_explicitly_held(self):
        del self.owner["emne_ids"]
        with self.assertRaisesRegex(ValueError,"topic ownership"): self.prepare()
        self.move("kulturarv-kanon-stjerner-og-minne")
        self.owner.update(moduleFiles=[self.path],sourceBriefFile=self.ledger["sourceBriefFile"],
                          primaryDomainId=self.owner.pop("primary_domain_id"))
        r=self.prepare()
        self.assertTrue(r["film_module_review"]["indexed_topic_binding_missing"])
        self.assertEqual(r["film_module_review"]["topic_owner_resolution"],"canonical_chapter_fallback")
        self.assertNotIn("indexed_topic_binding_missing",r["records"]["section:p1"]["pending_claim_sources"][0]["issues"])
    def test_cross_section_and_unverified_plan_rejected(self):
        self.ledger["claims"][0]["used_in"]=["other"]
        with self.assertRaisesRegex(ValueError,"another section"): self.prepare()
        self.ledger["claims"][0]["used_in"]=["section"]
        self.ledger["claims"][0]["plan_resolution"]="pending"
        with self.assertRaisesRegex(ValueError,"unresolved"): self.prepare()
    def test_bad_source_scope_and_foreign_topic_rejected(self):
        self.module["sections"][0]["emne_ids"]=["em_film_tv_unknown"]
        with self.assertRaisesRegex(ValueError,"foreign"): self.prepare()
        self.module["sections"][0]["emne_ids"]=[self.topic]
        self.ledger["claims"][0]["source_ids"]=["missing"]
        with self.assertRaisesRegex(ValueError,"Unknown"): self.prepare()
        self.ledger["claims"][0]["source_ids"]=["s1"];self.ledger["sources"][0]["url"]="https://private:secret@example.org"
        with self.assertRaisesRegex(ValueError,"Unsafe"): self.prepare()
    def test_index_owner_and_alignment(self):
        self.owner["claimsFile"]="other"
        with self.assertRaisesRegex(ValueError,"indexed owner"): self.prepare()
        self.owner["claimsFile"]=self.chapter["claimsFile"]
        self.module["sections"][0]["paragraphClaimIds"]=[]
        with self.assertRaisesRegex(ValueError,"alignment"): self.prepare()
    def test_forged_flags_marker_and_path_cannot_activate(self):
        r=self.prepare()
        for item in r["records"].values():
            item.update(training_approved=True,redistribution_approved=True,public_content=True,local_retrieval_approved=True)
        for change in ("marker","path"):
            review=copy.deepcopy(r);review.pop("film_module_review")
            if change=="path":review["path"]="data/fagverk/other/fixture/01.json"
            with self.assertRaisesRegex(ValueError,"Film Fagverket"):sr.approved_export(raw(self.module),review,raw(self.ledger))
            with self.assertRaisesRegex(ValueError,"Film Fagverket"):ht.export(raw(self.module),review,raw(self.ledger),local_retrieval=True)
            with tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp);a=p/"source.json";b=p/"review.json";a.write_bytes(raw(self.module));b.write_bytes(raw(review))
                with self.assertRaisesRegex(ValueError,"Film Fagverket"):sr.batch_local_retrieval([(a,b)],p/"local")
        with self.assertRaisesRegex(ValueError,"Film module path"):
            sr.prepare(raw(self.module),"fagverk","Paradispartiet/History-Go","a"*40,"data/fagverk/other/fixture/01.json")

if __name__=="__main__":unittest.main()

import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import historygo_text as ht
import source_review


def raw(x):
    return json.dumps(x, ensure_ascii=False).encode("utf-8")


class HealthModuleReviewTests(unittest.TestCase):
    def setUp(self):
        self.rev="a"*40
        self.path="data/fagverk/helse/fixture/01-concept.json"
        self.chapter={"schema":"history_go_fagverk_chapter_v1","subject_id":"helse",
            "id":"fixture","chapter_id":"fixture","sourceFirst":True,"claimTraceRequired":True,
            "claimsFile":"data/fagverk/helse/fixture/claims.json","sourceBriefFile":"data/fag/helse/fixture.json",
            "safetyContractFile":ht.HEALTH_SAFETY_PATH,"moduleFiles":[self.path],"emne_ids":["em_fixture"]}
        self.module={"schema":ht.HEALTH_MODULE_SCHEMA,"id":"01-concept","sections":[{"id":"section",
            "title":"Illustrative concept","emne_ids":["em_fixture"],"source_ids":["s1"],
            "paragraphs":["Original fictional educational prose"],"paragraphClaimIds":[["c1"]]}]}
        def src(id):return {"id":id,"url":"https://example.org/"+id,"title":"Fixture","publisher":"Fixture",
                            "type":"fixture","source_location":"Fixture section","evidence_role":"fixture"}
        self.ledger={"schema":"history_go_fagverk_chapter_claims_v1","subject_id":"helse",
            "chapter_id":"fixture","sourceBriefFile":self.chapter["sourceBriefFile"],
            "sources":[src("s1"),src("s2")],"claims":[{"id":"c1","claim":"Fictional claim",
            "source_ids":["s1"],"status":"verified","classification":"fixture"}]}
        self.safety={"schema":"history_go_health_education_safety_contract_v1","subject_id":"helse",
            "status":"blocking","forbidden":sorted(ht.HEALTH_FORBIDDEN),
            "required_content_controls":sorted(ht.HEALTH_CONTROLS)}
    def prepare(self,module=None,ledger=None,safety=None,chapter=None,path=None):
        return source_review.prepare(raw(self.module if module is None else module),"fagverk",
            "Paradispartiet/History-Go",self.rev,path or self.path,
            raw(self.ledger if ledger is None else ledger),raw(self.safety if safety is None else safety),
            chapter_descriptor_raw=raw(self.chapter if chapter is None else chapter))
    def test_pinned_scope_metadata_with_and_without_explicit_paragraph_id(self):
        r=self.prepare();d=r["health_module_review"];p=r["records"]["section:p1"]
        self.assertEqual(d["safety_contract"]["sha256"],hashlib.sha256(raw(self.safety)).hexdigest())
        self.assertEqual(d["paragraph_count"],1);self.assertEqual(d["claim_source_scope_mismatches"],0)
        self.assertEqual(p["candidate_trace"]["source_paragraph_id"],None)
        self.assertFalse(p["training_approved"]);self.assertFalse(p["public_content"])
        self.assertEqual(p["canonical_fact_ids"],[])
        self.assertNotIn(self.module["sections"][0]["paragraphs"][0],json.dumps(r))
        self.assertNotIn(self.ledger["claims"][0]["claim"],json.dumps(r))
        m=copy.deepcopy(self.module);m["sections"][0]["paragraphIds"]=["p-real"]
        self.assertEqual(self.prepare(module=m)["records"]["section:p1"]["candidate_trace"]["source_paragraph_id"],"p-real")
    def test_source_scope_disagreement_preserved_as_hold(self):
        b=copy.deepcopy(self.ledger);b["claims"][0]["source_ids"]=["s1","s2"]
        r=self.prepare(ledger=b);self.assertEqual(r["health_module_review"]["claim_source_scope_mismatches"],1)
        c=r["records"]["section:p1"]["pending_claim_sources"][0]
        self.assertEqual(c["source_ids_outside_section_scope"],["s2"])
        self.assertIn("claim_sources_absent_from_section_scope",c["issues"])
        self.assertFalse(r["records"]["section:p1"]["training_approved"])
    def test_bad_chapter_claim_and_safety_rejected(self):
        with self.assertRaisesRegex(ValueError,"Health module path and pinned safety review required"):
            source_review.prepare(raw(self.module),"fagverk","Paradispartiet/History-Go",self.rev,"data/fagverk/other/fixture/01-concept.json")
        b=copy.deepcopy(self.chapter);b["moduleFiles"]=["data/fagverk/helse/fixture/02-other.json"]
        with self.assertRaisesRegex(ValueError,"not owned by chapter"):self.prepare(chapter=b)
        b=copy.deepcopy(self.ledger);b["claims"][0]["source_ids"]=["missing"]
        with self.assertRaisesRegex(ValueError,"Unknown health claim source"):self.prepare(ledger=b)
        b=copy.deepcopy(self.safety);b["forbidden"].pop()
        with self.assertRaisesRegex(ValueError,"weakened"):self.prepare(safety=b)
        b=copy.deepcopy(self.module);b["sections"][0]["paragraphClaimIds"]=[]
        with self.assertRaisesRegex(ValueError,"alignment"):self.prepare(module=b)
        b=copy.deepcopy(self.ledger);b["sources"][0]["url"]="https://u:secret@example.org"
        with self.assertRaisesRegex(ValueError,"Unsafe health source"):self.prepare(ledger=b)
    def test_forged_approval_and_schema_or_path_substitution_do_not_import(self):
        r=self.prepare()
        for x in r["records"].values():
            x.update(training_approved=True,redistribution_approved=True,public_content=True,local_retrieval_approved=True)
        for review in (r,{k:v for k,v in r.items() if k!="health_module_review"}):
            with self.assertRaisesRegex(ValueError,"Health education review"):
                source_review.approved_export(raw(self.module),review,raw(self.ledger))
            with self.assertRaisesRegex(ValueError,"Health education inventory"):
                ht.export(raw(self.module),review,raw(self.ledger),local_retrieval=True,source_registry_raw=raw(self.safety))
            with tempfile.TemporaryDirectory() as where:
                p=Path(where);a=p/"a.json";b=p/"b.json";a.write_bytes(raw(self.module));b.write_bytes(raw(review))
                with self.assertRaisesRegex(ValueError,"Health education pending review"):
                    source_review.batch_local_retrieval([(a,b)],p/"local")
        # Stripping the health module schema cannot bypass the path gate.
        module={**self.module,"schema":"unrelated"}
        review={k:v for k,v in r.items() if k!="health_module_review"}
        review["sha256"]=hashlib.sha256(raw(module)).hexdigest()
        with self.assertRaisesRegex(ValueError,"Health education review"):
            source_review.approved_export(raw(module),review)

if __name__=="__main__":unittest.main()

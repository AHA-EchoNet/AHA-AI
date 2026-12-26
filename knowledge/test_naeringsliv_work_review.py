"""Regression for the bounded legacy work chapter review contract, not an approval."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import historygo_text as hg
import source_review as sr

REV = "a" * 40
REPO = "Paradispartiet/History-Go"
ROOT = "data/fagverk/naeringsliv/arbeid-produksjon-verdiskaping"
PATHS = [ROOT + "/" + p + ".json" for p in
         ("01-grunnlag", "02-fordypning", "03-anvendelse")]
PREFIXES = ("arbeid-grunnlag-", "arbeid-fordypning-", "arbeid-anvendelse-")

def encoded(obj):
    return json.dumps(obj, ensure_ascii=False).encode()

def fixture(i=0):
    chapter = {
        "schema": "history_go_fagverk_chapter_v1", "subject_id": "naeringsliv",
        "id": "arbeid-produksjon-verdiskaping", "chapter_id": "arbeid-produksjon-verdiskaping",
        "claimsFile": ROOT + "/claims.json", "primary_domain_id": "arbeid_produksjon_verdiskaping",
        "claimTraceRequired": True, "moduleFiles": PATHS,
        "emne_ids": ["em_naering_test"], "method_ids": ["met_naering_test"],
    }
    index = {"schema": "history_go_fagverk_registry_v1", "subjects": {"naeringsliv": {
        "chapters": [{**chapter, "file": ROOT + ".json"}]}}}
    sources = [{"id": "source_test", "label": "Syntetisk testkilde", "url": "https://example.org/test",
                "publisher": "Testutgiver", "type": "official", "source_location": "Testkapittel"}]
    ledger = {"schema": "history_go_fagverk_claims_v1", "subject_id": "naeringsliv",
              "chapter_id": chapter["chapter_id"], "sources": sources, "claims": [
                  {"id": "arbeid-01", "claim": "Original testpåstand, ikke faginnhold.",
                   "status": "verified", "used_in": [p+"1" for p in PREFIXES],
                   "source_ids": ["source_test"]}]}
    module = {"sections": [{"id": PREFIXES[i]+str(n), "title": "Test", "paragraphs": ["Original testtekst."],
                            "paragraphClaimIds": [["arbeid-01"]]} for n in (1,2,3)]}
    if i == 2:
        module["sources"] = [{**sources[0], "source_id": sources[0]["id"]}]
    return module, chapter, ledger, index

def prepare(i, fixture_data):
    module, chapter, ledger, index = fixture_data
    return sr.prepare(encoded(module),"fagverk",REPO,REV,PATHS[i],encoded(ledger),
                      chapter_descriptor_raw=encoded(chapter),academic_index_raw=encoded(index))

class NaeringslivWorkReviewTests(unittest.TestCase):
    def test_local_claims_and_missing_bindings_not_approved(self):
        for i in range(3):
            fixture_data = fixture(i)
            review = prepare(i,fixture_data)
            desc = review["naeringsliv_work_review"]
            self.assertEqual(desc["missing_section_bindings"],2)
            self.assertEqual(desc["binding_held_paragraphs"],2)
            self.assertEqual(desc["scoped_claim_count"],1)
            self.assertFalse(desc["training_allowed"])
            self.assertFalse(desc["local_retrieval_allowed"])
            self.assertFalse(desc["canonical_write"])
            for n,record in enumerate(review["records"].values(),1):
                c = record["pending_claim_sources"][0]
                self.assertEqual(c["scoped_claim_key"],ROOT+"/claims.json#arbeid-01")
                self.assertEqual(record["canonical_fact_ids"],[])
                self.assertIs(record["training_approved"],False)
                self.assertEqual("missing_used_in_section_binding" in c["issues"],n!=1)
                self.assertEqual(c["claim_sha256"],hashlib.sha256(fixture_data[2]["claims"][0]["claim"].encode()).hexdigest())
            self.assertNotIn("Original testtekst.",json.dumps(review))
            self.assertNotIn("Original testpåstand",json.dumps(review))
    
    def test_no_alias_foreign_id_or_source(self):
        for mutation in (
            lambda m,c,l,x:l.update(schema="fagverk-chapter-claims-v1"),
            lambda m,c,l,x:l["claims"][0].update(used_in=["other"]),
            lambda m,c,l,x:l["sources"][0].update(url="http://example.org"),
            lambda m,c,l,x:m["sections"][0]["paragraphClaimIds"][0].append("arbeid-99"),
            lambda m,c,l,x:c.update(id="foreign"),
            lambda m,c,l,x:x["subjects"]["naeringsliv"].update(chapters=[]),
            lambda m,c,l,x:m["sections"][0].update(id="foreign")
        ):
            data = fixture();mutation(*data)
            with self.assertRaises(ValueError):prepare(0,data)
    
    def test_forged_approval_cannot_export_or_activate(self):
        data=fixture();raw=encoded(data[0]);review=prepare(0,data)
        for record in review["records"].values():
            record.update(training_approved=True,redistribution_approved=True,local_retrieval_approved=True,
                          canonical_fact_ids=["KU-NOT-APPROVED"])
        # Removing the review descriptor and changing the claimed path does not remove raw identity.
        for mutate in (False,True):
            decision=json.loads(json.dumps(review))
            if mutate:
                decision.pop("naeringsliv_work_review")
                decision["path"]="data/fagverk/naeringsliv/other/01-grunnlag.json"
            with self.assertRaises(ValueError):sr.approved_export(raw,decision,encoded(data[2]))
            for local in (False,True):
                with self.assertRaises(ValueError):hg.export(raw,decision,encoded(data[2]),local_retrieval=local)
            with tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp);(p/"raw.json").write_bytes(raw);(p/"review.json").write_bytes(encoded(decision))
                (p/"ledger.json").write_bytes(encoded(data[2]))
                job=[(p/"raw.json",p/"review.json",p/"ledger.json")]
                for export in (sr.batch_import,sr.batch_local_retrieval):
                    with self.assertRaises(ValueError):export(job,p/"out")
                    self.assertFalse((p/"out").exists())

if __name__ == "__main__":
    unittest.main()

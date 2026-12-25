import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from source_review import prepare, approved_export, batch_import

REV="a"*40
REPO="Paradispartiet/Skrivekunstakademiet"
PATH="fag/skrivekunst/undervisning.md"
RAW="# Tema\nOriginalt testavsnitt.\n## Neste\nEt nytt avsnitt.\n".encode()


class ReviewTests(unittest.TestCase):
    def review(self):
        return prepare(RAW,"writing",REPO,REV,PATH)

    def test_metadata_only_pending(self):
        q=self.review()
        self.assertEqual(len(q["passages"]),2)
        self.assertNotIn("Originalt testavsnitt",json.dumps(q))
        self.assertTrue(all(d["training_approved"] is False for d in q["passages"].values()))
        with self.assertRaisesRegex(ValueError,"No explicitly approved"):
            approved_export(RAW,q)

    def test_partial_approval_rejected(self):
        q=self.review()
        q["passages"]["lines-1-2"]["training_approved"]=True
        with self.assertRaisesRegex(ValueError,"Partial approval"):
            approved_export(RAW,q)

    def approve(self,q):
        q["passages"]["lines-1-2"].update(training_approved=True,
            redistribution_approved=True,public_content=True,title="Test",
            rights="Synthetic test permission",reviewer="test reviewer",
            group_id="test-group",canonical_fact_ids=["test-fact"])

    def test_selected_only(self):
        q=self.review()
        self.approve(q)
        rows=approved_export(RAW,q)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["content"]["text"],"# Tema\nOriginalt testavsnitt.")
        self.assertNotIn("Et nytt avsnitt",rows[0]["content"]["text"])

    def test_source_mismatch(self):
        q=self.review()
        self.approve(q)
        with self.assertRaisesRegex(ValueError,"mismatch"):
            approved_export(RAW+b" ",q)
        q["repository"]="Other/repo"
        with self.assertRaises(ValueError):
            approved_export(RAW,q)

    def test_batch_requires_full_production_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            src=root/"source";src.write_bytes(RAW)
            review=root/"review.json";q=self.review();self.approve(q)
            review.write_text(json.dumps(q))
            with self.assertRaises(ValueError):
                batch_import([(src,review),(src,review)],root/"out")
            self.assertFalse((root/"out").exists())
            # A single source group cannot satisfy all required splits.
            with self.assertRaises(ValueError):
                batch_import([(src,review)],root/"out")
            self.assertFalse((root/"out").exists())

    def test_fagverk_queue_exposes_trace_without_exporting_text(self):
        doc={"sections":[{"id":"s","title":"Test","paragraphs":["Synthetic paragraph."],
                          "paragraphClaimIds":[["claim-1"]]}],
             "concepts":[{"id":"x","term":"Test","definition":"Synthetic definition."}]}
        raw=json.dumps(doc).encode()
        q=prepare(raw,"fagverk","Paradispartiet/History-Go",REV,"data/fagverk/demo.json")
        rec=q["records"]
        self.assertEqual(rec["s:p1"]["candidate_trace"]["type"],"legacy_claim_reference")
        self.assertEqual(rec["s:p1"]["candidate_trace"]["source_claim_ids"],["claim-1"])
        self.assertEqual(rec["concept:x"]["candidate_trace"]["type"],"concept_definition")
        self.assertEqual(rec["concept:x"]["candidate_trace"]["source_claim_ids"],[])
        self.assertNotIn("Synthetic definition.",json.dumps(q))
        decision=rec["concept:x"]
        decision.update(training_approved=True,redistribution_approved=True,public_content=True,
                        rights="Synthetic fixture",reviewer="Test",group_id="synthetic",canonical_fact_ids=["fixture:x"])
        self.assertEqual(approved_export(raw,q)[0]["origin"]["trace_type"],"concept_definition")
        decision["candidate_trace"]["type"]="claim_supported"
        with self.assertRaisesRegex(ValueError,"candidate trace mismatch"):
            approved_export(raw,q)

    def test_dictionary_pending_excludes_unverified(self):
        doc={"schema_version":1,"entries":[
            {"id":"sp-00001","status":"kildekontrollert","sources":[{"verification":"verified","url":"https://example.org"}]},
            {"id":"sp-00002","status":"kandidat","sources":[]}]}
        q=prepare(json.dumps(doc).encode(),"language","EchoNetAHA/AHA-EchoNet",REV,
                  "knowledge/sprakbibliotek/intake.nb.json")
        self.assertEqual(list(q["entries"]),["sp-00001"])
        self.assertEqual(q["excluded_candidates"],1)


class FagverkRegistryTests(unittest.TestCase):
    path="data/fagverk/test/chapter/01.json"
    repo="Paradispartiet/History-Go"

    def setUp(self):
        self.doc={"sections":[{"id":"s","title":"Test","paragraphs":["Fiktivt faktum."],
                              "paragraphClaimIds":[["c1","c2"]]}],
                  "concepts":[{"id":"x","term":"Begrep","definition":"Fiktiv definisjon."}]}
        self.registry={"schema":"history_go_fagverk_claim_registry_v1","chapter_id":"chapter","subject_id":"test",
                       "sources":[{"id":"src","url":"https://example.invalid/source","label":"Fiktiv kilde",
                                   "publisher":"Test","type":"fixture","source_location":"Del 1"}],
                       "claims":[{"id":cid,"claim":"Fiktiv påstand "+cid,"status":"verified","used_in":["s"],
                                  "source_ids":["src"]} for cid in ("c1","c2")]}

    def raw(self):
        return json.dumps(self.doc).encode()

    def reg(self):
        return json.dumps(self.registry).encode()

    def queue(self):
        return prepare(self.raw(),"fagverk",self.repo,REV,self.path,self.reg())

    def approve(self,q,key="s:p1"):
        q["records"][key].update(training_approved=True,redistribution_approved=True,public_content=True,
            rights="Synthetic fixture only",reviewer="Test",group_id="test",canonical_fact_ids=["fact:1"])

    def test_pending_exact_metadata_no_source_text(self):
        q=self.queue()
        self.assertEqual(q["claim_registry"]["path"],"data/fagverk/test/chapter/claims.json")
        self.assertEqual(q["records"]["concept:x"]["registered_claim_sources"],[])
        self.assertEqual([r["claim_id"] for r in q["records"]["s:p1"]["registered_claim_sources"]],["c1","c2"])
        self.assertNotIn("Fiktiv påstand",json.dumps(q))
        self.assertNotIn("Fiktivt faktum",json.dumps(q))
        with self.assertRaisesRegex(ValueError,"No explicitly approved"):
            approved_export(self.raw(),q,self.reg())

    def test_explicit_approval_exact_provenance_and_normalization(self):
        from knowledge import normalize
        q=self.queue();self.approve(q)
        rows=approved_export(self.raw(),q,self.reg())
        self.assertEqual(len(rows),1)
        ref=normalize(rows[0])["evidence"][0]["origin"]
        self.assertEqual(ref["registered_claim_sources"],q["records"]["s:p1"]["registered_claim_sources"])
        self.assertEqual(ref["claim_registry"],q["claim_registry"])
        self.assertEqual(rows[0]["canonical_fact_ids"],["fact:1"])
        self.assertNotIn("Fiktiv påstand",json.dumps(rows))
        q=self.queue();self.approve(q,"concept:x")
        self.assertNotIn("claim_registry",approved_export(self.raw(),q,self.reg())[0]["origin"])

    def test_registry_missing_stale_and_tampered_review(self):
        q=self.queue();self.approve(q)
        with self.assertRaises(ValueError):
            approved_export(self.raw(),q)
        with self.assertRaisesRegex(ValueError,"digest mismatch"):
            approved_export(self.raw(),q,self.reg()+b" ")
        q["records"]["s:p1"]["registered_claim_sources"][0]["sources"][0]["url"]="https://example.invalid/forged"
        with self.assertRaisesRegex(ValueError,"review mismatch"):
            approved_export(self.raw(),q,self.reg())

    def test_bad_registry_inputs(self):
        cases=[
            lambda r:r.update(chapter_id="other"),
            lambda r:r.update(subject_id="other"),
            lambda r:r.update(schema="other"),
            lambda r:r["claims"][0].update(status="pending"),
            lambda r:r["claims"][0].update(used_in=["other"]),
            lambda r:r["claims"].pop(0),
            lambda r:r["claims"][0].update(source_ids=["missing"]),
            lambda r:r["claims"][0].update(source_ids=["src","src"]),
            lambda r:r["sources"][0].update(url="https://u:p@example.invalid"),
            lambda r:r["sources"].append(dict(r["sources"][0])),
            lambda r:r["claims"].append(dict(r["claims"][0]))]
        for case in cases:
            self.setUp()
            case(self.registry)
            with self.subTest(case=case),self.assertRaises(ValueError):
                self.queue()

    def test_normalization_rejects_forged_origin(self):
        from knowledge import normalize
        from copy import deepcopy
        q=self.queue();self.approve(q)
        base=approved_export(self.raw(),q,self.reg())[0]
        for change in (
            lambda r:r["origin"]["registered_claim_sources"].pop(),
            lambda r:r["origin"]["claim_registry"].update(revision="b"*40),
            lambda r:r["origin"]["claim_registry"].update(path="data/fagverk/test/wrong/claims.json",chapter_id="wrong"),
            lambda r:r["origin"]["registered_claim_sources"][0]["sources"][0].update(url="http://example.invalid"),
            lambda r:r["origin"]["registered_claim_sources"][0]["sources"].__setitem__(0,{**r["origin"]["registered_claim_sources"][0]["sources"][0],"label":"Different label"}),
        ):
            row=deepcopy(base);change(row)
            with self.assertRaises(ValueError):normalize(row)

    def test_batch_passes_same_pinned_registry_without_new_gate(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            src,review,reg=(root/n for n in ("source.json","review.json","claims.json"))
            src.write_bytes(self.raw());reg.write_bytes(self.reg())
            q=self.queue();self.approve(q);review.write_text(json.dumps(q))
            seen=[]
            def freeze_check(inputs,out,demo):
                self.assertFalse(demo)
                rows=[json.loads(line) for line in inputs[0].read_text().splitlines()]
                seen.extend(rows)
                return {"test":True}
            with patch("source_review.freeze",side_effect=freeze_check):
                self.assertEqual(batch_import([(src,review,reg)],root/"out"),{"test":True})
            self.assertEqual(seen[0]["origin"]["claim_registry"],q["claim_registry"])
            with self.assertRaises(ValueError):
                batch_import([(src,review)],root/"out")


class LegacyRegistryCandidateTests(unittest.TestCase):
    repo=FagverkRegistryTests.repo
    setUp=FagverkRegistryTests.setUp
    approve=FagverkRegistryTests.approve
    def pending_psychology(self):
        doc={**self.doc,"schema":"history_go_fagverk_chapter_module_v1",
             "chapter_id":"chapter","subject_id":"psykologi"}
        reg={**self.registry,"schema":"history_go_fagverk_chapter_claims_v1","subject_id":"psykologi"}
        for claim in reg["claims"]:
            claim.pop("status");claim.pop("used_in")
        return json.dumps(doc).encode(),json.dumps(reg).encode()

    def test_psychology_metadata_is_not_a_verified_citation(self):
        from historygo_text import export
        raw,reg=self.pending_psychology()
        q=prepare(raw,"fagverk",self.repo,REV,"data/fagverk/psykologi/chapter/01.json",reg)
        self.assertEqual(q["pending_claim_registry"]["scope"],"pending_only")
        self.assertNotIn("claim_registry",q)
        self.assertEqual(q["records"]["s:p1"]["pending_claim_sources"][0]["status"],"pending_factual_and_rights_review")
        self.assertNotIn("registered_claim_sources",q["records"]["s:p1"])
        self.assertNotIn("Fiktiv påstand",json.dumps(q))
        self.approve(q)
        for fn in [lambda:approved_export(raw,q,reg),lambda:approved_export(raw,q),lambda:export(raw,q)]:
            with self.assertRaisesRegex(ValueError,"review-only"):fn()

    def test_internal_psychology_reference_is_not_external_evidence(self):
        raw,reg=self.pending_psychology();j=json.loads(reg)
        j["sources"][0].update(type="internal_place_record",url="data/places/psykologi/demo.json")
        q=prepare(raw,"fagverk",self.repo,REV,"data/fagverk/psykologi/chapter/01.json",json.dumps(j).encode())
        pending=q["records"]["s:p1"]["pending_claim_sources"][0]
        self.assertEqual(pending["sources"],[])
        self.assertEqual(pending["issues"],[{"source_id":"src","reason":"internal_place_reference_requires_review","repository_path":"data/places/psykologi/demo.json"}])

    def test_psychology_scope_or_missing_claim_blocks(self):
        raw,reg=self.pending_psychology()
        for change in [lambda x:x.update(chapter_id="wrong"),lambda x:x["claims"].pop(0),
                       lambda x:x["sources"].append(dict(x["sources"][0]))]:
            j=json.loads(reg);change(j)
            with self.assertRaises(ValueError):
                prepare(raw,"fagverk",self.repo,REV,"data/fagverk/psykologi/chapter/01.json",json.dumps(j).encode())

    def test_historical_two_registry_binding_and_missing_module_citation(self):
        doc={**self.doc,"claimIds":["c1","c2"],"sources":[]}
        claims={"registry_id":"claims_historie_canonical_v1","schema_version":"1.0","subject_id":"historie","status":"active_production",
                "claims":[{"claim_id":c,"source_ids":["src"]} for c in ("c1","c2")]}
        sources={"registry_id":"sources_historie_canonical_v1","schema_version":"1.0","subject_id":"historie","status":"active_production",
                 "sources":[{"source_id":"src","url":"https://example.invalid/history","title":"Source","publisher":"Test","source_type":"test"}]}
        path="data/fagverk/historie/chapter/01.json"
        raw,reg,source=map(lambda x:json.dumps(x).encode(),(doc,claims,sources))
        q=prepare(raw,"fagverk",self.repo,REV,path,reg,source)
        self.assertEqual(q["pending_claim_registry"]["source_registry"]["path"],"data/fag/historie/sources_historie_canonical_v1.json")
        self.assertEqual(q["records"]["s:p1"]["pending_claim_sources"][0]["issues"],[{"source_id":"src","reason":"module_source_missing_or_mismatch"}])
        self.assertNotIn("source_location",q["records"]["s:p1"]["pending_claim_sources"][0]["sources"][0])
        self.approve(q)
        with self.assertRaisesRegex(ValueError,"review-only"):approved_export(raw,q,reg)
        with self.assertRaises(ValueError):prepare(raw,"fagverk",self.repo,REV,path,reg)
        sources["subject_id"]="other"
        with self.assertRaises(ValueError):prepare(raw,"fagverk",self.repo,REV,path,reg,json.dumps(sources).encode())


if __name__=="__main__":
    unittest.main()

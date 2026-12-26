import copy,hashlib,json,tempfile,unittest
from pathlib import Path
import historygo_text,source_review

def raw(x):return json.dumps(x,ensure_ascii=False).encode()

class LiteratureFoundationReviewTests(unittest.TestCase):
    def setUp(self):
        self.prefix=historygo_text.LITERATURE_MODULE_ROOT
        self.path=self.prefix+"test_chapter/01-metode.json"
        self.rev="a"*40
        self.module={"schema":historygo_text.LITERATURE_MODULE_SCHEMA,"id":"lit-test-01","title":"Metode",
            "sections":[{"id":"topic","title":"Test","coverageTopic":"topic","paragraphs":["Originalt testavsnitt."],
              "paragraphClaimIds":[["lit-01","lit-02"]],"editorialStatus":"editorial_ready_v1"}],
            "workedExamples":[{"text":"Hypotetisk eksempel."}],"commonMisconceptions":[{"text":"Konstruert misforståelse."}]}
        self.chapter={"schema":"history_go_literature_foundation_chapter_v1","subject":"litteratur","id":"test_chapter",
            "claimsFile":self.prefix+"test_chapter/claims.json","moduleFiles":[self.path],"coverage_topics":["topic"]}
        self.index={"schema":"history_go_literature_scientific_package_v1","subject_id":"litteratur","files":{"foundation_chapters":["foundation_texts/test_chapter.json"]}}
        self.ledger={"schema":"history_go_fagverk_claims_v1","subject_id":"litteratur","chapter_id":"test_chapter","verification_status":"verified",
            "sources":[{"id":"src","label":"Konstruert kilde","publisher":"Eksempel","type":"fiction","source_location":"test","url":"https://example.org/test"}],
            "claims":[{"id":"lit-01","claim":"Konstruert påstand én.","status":"verified","source_ids":["src"]},
                      {"id":"lit-02","claim":"Konstruert påstand to.","status":"verified","source_ids":["src"]}]}
    def prepare(self,**kw):
        return source_review.prepare(raw(kw.get("module",self.module)),"fagverk","Paradispartiet/History-Go",kw.get("revision",self.rev),kw.get("path",self.path),
          raw(kw.get("ledger",self.ledger)),chapter_descriptor_raw=raw(kw.get("chapter",self.chapter)),academic_index_raw=raw(kw.get("index",self.index)))
    def test_review_has_scoped_ids_hashes_no_text(self):
        r=self.prepare();self.assertEqual(r["excluded_candidates"],2)
        d=r["literature_module_review"];self.assertEqual(d["paragraph_count"],1);self.assertEqual(d["scoped_claim_count"],2)
        self.assertEqual(d["chapter_descriptor"]["sha256"],hashlib.sha256(raw(self.chapter)).hexdigest())
        x=r["records"]["topic:p1"];self.assertFalse(x["training_approved"]);self.assertFalse(x["public_content"]);self.assertEqual(x["canonical_fact_ids"],[])
        self.assertEqual([s["scoped_claim_key"]for s in x["pending_claim_sources"]],["test_chapter:lit-01","test_chapter:lit-02"])
        b=raw(r).decode();self.assertNotIn("Originalt testavsnitt.",b);self.assertNotIn("Konstruert påstand én.",b);self.assertNotIn("Hypotetisk eksempel.",b)
    def test_index_chapter_and_ledger_identity(self):
        bad=copy.deepcopy(self.index);bad["files"]["foundation_chapters"]=["foundation_texts/other.json"]
        with self.assertRaisesRegex(ValueError,"canonical index"):self.prepare(index=bad)
        bad=copy.deepcopy(self.chapter);bad["moduleFiles"]=[self.prefix+"other/01-metode.json"]
        with self.assertRaisesRegex(ValueError,"escapes canonical chapter"):self.prepare(chapter=bad)
        bad=copy.deepcopy(self.ledger);bad["chapter_id"]="other"
        with self.assertRaisesRegex(ValueError,"identity mismatch"):self.prepare(ledger=bad)
        with self.assertRaisesRegex(ValueError,"Pin a full commit SHA"):self.prepare(revision="main")
        with self.assertRaises(ValueError):self.prepare(path=self.prefix+"../other/01-metode.json")
    def test_malformed_claim_and_scope(self):
        bad=copy.deepcopy(self.module);bad["sections"][0]["coverageTopic"]="unlisted"
        with self.assertRaisesRegex(ValueError,"escapes chapter"):self.prepare(module=bad)
        bad=copy.deepcopy(self.module);bad["sections"][0]["paragraphClaimIds"]=[["lit-01","lit-01"]]
        with self.assertRaisesRegex(ValueError,"duplicate"):self.prepare(module=bad)
        bad=copy.deepcopy(self.ledger);bad["claims"][0]["source_ids"]=["missing"]
        with self.assertRaisesRegex(ValueError,"Unresolved literature source"):self.prepare(ledger=bad)
        bad=copy.deepcopy(self.ledger);bad["sources"][0]["url"]="https://user:pw@example.org"
        with self.assertRaisesRegex(ValueError,"Invalid literature source provenance"):self.prepare(ledger=bad)
    def test_forged_flags_and_marker_removal_blocked(self):
        review=self.prepare()
        for rec in review["records"].values():
            rec.update(training_approved=True,redistribution_approved=True,public_content=True,local_retrieval_approved=True)
        with self.assertRaisesRegex(ValueError,"Literature module review"):
            source_review.approved_export(raw(self.module),review,raw(self.ledger))
        with self.assertRaisesRegex(ValueError,"Literature foundation module inventory"):
            historygo_text.export(raw(self.module),review,raw(self.ledger),local_retrieval=True)
        review.pop("literature_module_review")
        with self.assertRaisesRegex(ValueError,"Literature module review"):
            source_review.approved_export(raw(self.module),review,raw(self.ledger))
        with self.assertRaisesRegex(ValueError,"Literature foundation module inventory"):
            historygo_text.export(raw(self.module),review,raw(self.ledger),local_retrieval=True)
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);p=d/"module.json";q=d/"review.json";p.write_bytes(raw(self.module));q.write_bytes(raw(review))
            with self.assertRaisesRegex(ValueError,"Literature module pending review"):
                source_review.batch_local_retrieval([(p,q)],d/"local")
    def test_wrong_schema_cannot_use_path(self):
        bad=copy.deepcopy(self.module);bad["schema"]="history_go_fagverk_chapter_module_v1"
        with self.assertRaisesRegex(ValueError,"identity mismatch"):self.prepare(module=bad)
if __name__=="__main__":unittest.main()

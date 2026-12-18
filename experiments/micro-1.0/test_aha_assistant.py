import tempfile
import unittest
import shutil
from pathlib import Path

from aha_assistant import ask, retrieve, load_index
from freeze_corpus import freeze

DEMO=Path(__file__).resolve().parents[2]/"knowledge"/"examples"/"demo.jsonl"


class AssistantTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)/"corpus"
        self.id=freeze([DEMO],self.root,demo=True)["corpus_id"]
        # Serving can run with no training or exam files at all.
        shutil.rmtree(self.root/"trainer")
        shutil.rmtree(self.root/"evaluation")

    def tearDown(self):
        self.temp.cleanup()

    def test_retrieval_quote_and_citation(self):
        rows,_=load_index(self.root,self.id,True)
        r=rows[0]
        result=ask(self.root,self.id,r["title"],True)
        self.assertEqual(result["status"],"sources_found")
        hit=next(e for e in result["evidence"] if e["record_id"]==r["id"])
        self.assertEqual(hit["quote"],r["text"])
        self.assertEqual(hit["citations"][0]["url"],r["source"]["url"])
        self.assertIsNone(result["answer"])

    def test_stopwords_do_not_match(self):
        self.assertEqual(ask(self.root,self.id,"Hva er det?",True)["status"],"no_relevant_source")

    def test_unknown_never_calls_model(self):
        def fail(prompt):
            self.fail("Model must not be called without a source")
        result=ask(self.root,self.id,"kvantebananzxyz",True,predict=fail,token_budget=lambda p:True)
        self.assertNotIn("experimental_generation",result)

    def test_demo_opt_in_and_manifest(self):
        with self.assertRaises(ValueError):
            ask(self.root,self.id,"Bok")
        with self.assertRaises(ValueError):
            ask(self.root,"0"*64,"Bok",True)

    def test_tampered_index(self):
        with (self.root/"retrieval"/"search.jsonl").open("ab") as f:
            f.write(b" ")
        with self.assertRaisesRegex(ValueError,"checksum"):
            ask(self.root,self.id,"Bok",True)

    def test_draft_not_answer(self):
        rows,_=load_index(self.root,self.id,True)
        r=rows[0]
        def draft(prompt):
            self.assertIn(r["text"],prompt)
            return {"continuation":"Oppdiktet påstand","valid_utf8":True}
        result=ask(self.root,self.id,r["title"],True,predict=draft,token_budget=lambda p:True)
        self.assertIsNone(result["answer"])
        self.assertEqual(result["experimental_generation"]["status"],"unverified")

    def test_context_budget(self):
        rows,_=load_index(self.root,self.id,True)
        def fail(prompt):
            self.fail("Context overflow")
        result=ask(self.root,self.id,rows[0]["title"],True,predict=fail,token_budget=lambda p:False)
        self.assertEqual(result["experimental_generation"]["status"],"context_too_long")


    def test_response_audit_marks_sources_and_abstention(self):
        rows,_=load_index(self.root,self.id,True)
        r=ask(self.root,self.id,rows[0]["title"],True)
        self.assertEqual(r["answer_audit"]["kind"],"source_candidates")
        self.assertTrue(r["answer_audit"]["source_binding_checked"])
        self.assertFalse(r["answer_audit"]["factual_truth_verified"])
        self.assertTrue(r["answer_audit"]["synthetic_demo"])
        missing=ask(self.root,self.id,"kvantebananzxyz",True)
        self.assertEqual(missing["answer_audit"]["kind"],"abstention")
        self.assertEqual(missing["answer_audit"]["source_count"],0)

    def test_response_audit_rejects_mutated_sources_and_invented_answer(self):
        import copy
        from answer_audit import audit
        rows,_=load_index(self.root,self.id,True)
        q=rows[0]["title"]
        result=ask(self.root,self.id,q,True)
        for change in (lambda r:r["evidence"][0].update(quote="Invented text"),
                       lambda r:r["evidence"][0].update(record_id="unknown"),
                       lambda r:r["evidence"][0]["citations"][0].update(revision="changed"),
                       lambda r:r.update(answer="Unsupported conclusion"),
                       lambda r:r["evidence"].append(r["evidence"][0])):
            bad=copy.deepcopy(result)
            change(bad)
            with self.assertRaises(ValueError):
                audit(bad,rows,q,self.id,"demo")

    def test_grounded_extraction_replay_and_draft_separation(self):
        import copy
        from answer_audit import audit
        from role_find import find_grounded
        rows,_=load_index(self.root,self.id,True)
        row=dict(rows[0],text="Åsa åpnet esken. Rune lukket døren.")
        question="Hvem åpnet?"
        grounded=find_grounded([row],question)
        result=dict(question=question,corpus_id=self.id,corpus_mode="demo",
                    status="grounded_answer",answer=grounded["answer"],evidence=grounded["evidence"])
        quality=audit(result,[row],question,self.id,"demo")
        self.assertTrue(quality["extraction_replayed"])
        self.assertEqual(result["answer"],"Åsa")
        for changes in (dict(answer="Rune"),dict(experimental_generation={"status":"unverified","text":"Ada","valid_utf8":True})):
            with self.assertRaises(ValueError):
                audit(dict(result,**changes),[row],question,self.id,"demo")
        bad=copy.deepcopy(result)
        bad["evidence"][0]["quote"]="Rune lukket døren."
        with self.assertRaises(ValueError):
            audit(bad,[row],question,self.id,"demo")

    def test_cached_and_uncached_search_are_identical(self):
        from aha_assistant import VerifiedIndexCache
        from unittest.mock import patch
        import aha_assistant
        rows,_=load_index(self.root,self.id,True)
        cache=VerifiedIndexCache(self.root,self.id,True)
        cases=[(r["title"],None) for r in rows]+[
            ("Hvem fant?",None),("Hva er det?",None),
            (rows[0]["title"],rows[0]["title"]),("kvantebananzxyz",None)]
        with patch("aha_assistant.parse_index",wraps=aha_assistant.parse_index) as parse:
            for q,topic in cases:
                result=ask(self.root,self.id,q,True,topic=topic,index_cache=cache)
                self.assertEqual(result,ask(self.root,self.id,q,True,topic=topic))
            self.assertEqual(parse.call_count,len(cases)+1)

    def test_cached_bytes_are_still_verified_after_tampering(self):
        from aha_assistant import VerifiedIndexCache
        cache=VerifiedIndexCache(self.root,self.id,True)
        ask(self.root,self.id,"Bok",True,index_cache=cache)
        for name in ("manifest.json","manifest.sha256","retrieval/search.jsonl"):
            p=self.root/name
            original=p.read_bytes()
            p.write_bytes(b"changed"+original[7:])
            with self.assertRaises(ValueError):
                ask(self.root,self.id,"Bok",True,index_cache=cache)
            p.write_bytes(original)
            ask(self.root,self.id,"Bok",True,index_cache=cache)
        with self.assertRaises(ValueError):
            ask(self.root,self.id,"Bok",False,index_cache=cache)
        with self.assertRaises(ValueError):
            ask(self.root,"0"*64,"Bok",True,index_cache=cache)

    def test_response_mutation_does_not_change_cached_index(self):
        from aha_assistant import VerifiedIndexCache
        rows,_=load_index(self.root,self.id,True)
        q=rows[0]["title"]
        cache=VerifiedIndexCache(self.root,self.id,True)
        original=ask(self.root,self.id,q,True,index_cache=cache)
        altered=ask(self.root,self.id,q,True,index_cache=cache)
        altered["evidence"][0]["citations"][0]["revision"]="changed"
        altered["evidence"][0]["quote"]="fake"
        self.assertEqual(ask(self.root,self.id,q,True,index_cache=cache),original)

if __name__=="__main__":
    unittest.main()

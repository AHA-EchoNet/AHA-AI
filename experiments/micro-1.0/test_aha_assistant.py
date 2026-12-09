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


if __name__=="__main__":
    unittest.main()

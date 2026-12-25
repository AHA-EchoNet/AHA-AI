"""Exact reviewed local questions remain source-bound, not inferred model answers."""
import copy
import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path

from aha_web import make_server
from freeze_corpus import freeze_local_retrieval
from aha_assistant import ask
from knowledge import normalize, LOCAL_RETRIEVAL_SCOPE, LOCAL_RETRIEVAL_AUTH
from role_find import REVIEWED_QUESTION_SELECTOR, reviewed_question_match

QUESTION="Hva undersøkte den fiktive Byplanstudien?"
TITLE="Fiktiv byplanstudie"

def fixture(suffix="one",title=TITLE,question=QUESTION):
    claim="synthetic:"+suffix
    return dict(id="synthetic:"+suffix,kind="subject",language="nb",title=title,
                group_id="synthetic:"+suffix,canonical_fact_ids=[claim],
                approved=True,public_content=True,use_scope=LOCAL_RETRIEVAL_SCOPE,
                authorization=dict(LOCAL_RETRIEVAL_AUTH),
                source=dict(url="https://github.com/Paradispartiet/History-Go/blob/"+"a"*40+"/data/fagverk/test/"+suffix+".json",revision="test",
                            rights="synthetic fixture",reviewer="test fixture"),
                origin=dict(record_key="concept:"+suffix,trace_type="concept_definition",claim_ids=[],
                            local_editorial_summary=dict(note_type="original_editorial_summary",
                              source_locator="synthetic example",source_claim_reference=claim,reviewed_questions=[question])),
                content=dict(text=f"Den fiktive byplanstudien {suffix} beskriver parker og torg."))

class ReviewedQuestionsTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
    def tearDown(self):
        self.temp.cleanup()
    def corpus(self,rows,name="local"):
        path=self.root/(name+".jsonl")
        path.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in rows),encoding="utf-8")
        out=self.root/name
        return out,freeze_local_retrieval([path],out)["corpus_id"]
    def test_exact_reviewed_question_and_boundary(self):
        row=fixture();out,cid=self.corpus([row])
        r=ask(out,cid,QUESTION,local_retrieval=True)
        self.assertEqual(r["status"],"grounded_answer")
        self.assertEqual(r["answer"],row["content"]["text"])
        self.assertEqual(r["grounded"]["method"],REVIEWED_QUESTION_SELECTOR)
        self.assertTrue(r["answer_audit"]["extraction_replayed"])
        self.assertIn(QUESTION,r["evidence"][0]["citations"][0]["origin"]["local_editorial_summary"]["reviewed_questions"])
        for question in [QUESTION.upper(),QUESTION[:-1],"  "+QUESTION+"  "]:
            self.assertEqual(ask(out,cid,question,local_retrieval=True)["answer"],r["answer"])
        for question in ["Hva beviste den fiktive Byplanstudien?","Hva undersøkte den fiktive Byplanstudien i 2025?","Hva undersøkte den andre fiktive Byplanstudien?"]:
            self.assertIsNone(ask(out,cid,question,local_retrieval=True)["answer"])
    def test_alias_collision_fails_closed(self):
        out,cid=self.corpus([fixture(),fixture("two","En annen fiktiv studie")])
        r=ask(out,cid,QUESTION,local_retrieval=True)
        self.assertEqual(r["status"],"ambiguous")
        self.assertIsNone(r["answer"])
    def test_title_collision_fails_closed(self):
        q="Hva er Fiktiv byplanstudie?"
        out,cid=self.corpus([fixture("one","Fiktiv studie av areal",q),fixture("two",TITLE,"Hva er den andre fiktive studien?")])
        r=ask(out,cid,q,local_retrieval=True)
        self.assertEqual(r["status"],"ambiguous")
        self.assertIsNone(r["answer"])
    def test_reject_malformed_and_nonlocal(self):
        row=fixture()
        with self.assertRaises(ValueError):normalize(row)
        for bad in [[],[QUESTION,QUESTION.upper()],["<script>?"],["No question mark"],[QUESTION+"?"]]:
            x=copy.deepcopy(row);x["origin"]["local_editorial_summary"]["reviewed_questions"]=bad
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                normalize(x,local_retrieval=True)
        x=copy.deepcopy(row);x["authorization"]["training_approved"]=True
        with self.assertRaises(ValueError):normalize(x,local_retrieval=True)
    def test_every_citation_requires_same_explicit_question(self):
        row=normalize(fixture(),local_retrieval=True)
        self.assertTrue(reviewed_question_match(row,QUESTION))
        other=copy.deepcopy(row["evidence"][0])
        other["origin"]["local_editorial_summary"].pop("reviewed_questions")
        row["evidence"].append(other)
        self.assertFalse(reviewed_question_match(row,QUESTION))
        row["evidence"].pop()
        row["authorization"]["factual_reviewed"]=1
        self.assertFalse(reviewed_question_match(row,QUESTION))
    def test_http_source_replay_and_tampered_context(self):
        out,cid=self.corpus([fixture()])
        server=make_server(out,cid,port=0,local_retrieval=True)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def post(q,ctx=None):
            conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
            try:
                conn.request("POST","/api/ask",json.dumps({"question":q,"dialogue":ctx or {}}),
                             headers={"Content-Type":"application/json","X-AHA-Request":"1"})
                r=conn.getresponse();return r.status,json.loads(r.read())
            finally:conn.close()
        try:
            st,a=post(QUESTION);self.assertEqual(st,200);self.assertTrue(a["dialogue"])
            st,b=post("Vis kilden",a["dialogue"]);self.assertEqual(st,200);self.assertEqual(a["evidence"],b["evidence"])
            st,c=post("Hvorfor?",a["dialogue"]);self.assertEqual(st,200);self.assertIsNone(c["answer"])
            forged=copy.deepcopy(a["dialogue"]);forged["grounded_context"]["question"]="Hva fant studien i 2025?"
            st,d=post("Vis kilden",forged);self.assertEqual(st,200);self.assertFalse(d.get("evidence"))
        finally:server.shutdown();server.server_close();thread.join()

if __name__=="__main__":unittest.main()

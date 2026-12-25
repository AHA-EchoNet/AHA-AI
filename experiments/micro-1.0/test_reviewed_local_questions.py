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
    def test_complete_reviewed_paragraph_preserves_qualifiers(self):
        row=fixture()
        text=("Den fiktive studien undersøker lokale parker. "
              "Materialet gir en beskrivelse av ett sted. "
              "Det beviser ikke at alle byer er like.")
        row["content"]["text"]=text
        row["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
        out,cid=self.corpus([row])
        r=ask(out,cid,QUESTION,local_retrieval=True)
        self.assertEqual(r["answer"],text)
        self.assertEqual(r["evidence"][0]["quote"],text)
        x=copy.deepcopy(row);x["origin"]["local_editorial_summary"].pop("reviewed_paragraph")
        out,cid=self.corpus([x],"unapproved-paragraph")
        self.assertEqual(ask(out,cid,QUESTION,local_retrieval=True)["status"],"needs_review")
        for invalid in ["For kort.", "Første setning. <script>Andre setning.", "Første setning. Andre setning. Tredje setning. Fjerde setning. Femte setning."]:
            x=copy.deepcopy(row);x["content"]["text"]=invalid
            with self.subTest(invalid=invalid),self.assertRaises(ValueError):
                normalize(x,local_retrieval=True)

    def test_novel_formulation_suggests_subject_without_answer(self):
        a=fixture("one","Fiktiv Oakland-studie","Hva undersøkte den fiktive Oakland-studien?")
        a["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
        a["content"]["text"]="Studien beskriver parker i Oakland. Den gjelder en avgrenset observasjon."
        b=fixture("two","Fiktiv Sandvik-studie","Hva undersøkte den fiktive Sandvik-studien?")
        b["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
        b["content"]["text"]="Studien beskriver torg i Sandvik. Den gjelder en avgrenset observasjon."
        out,cid=self.corpus([a,b])
        r=ask(out,cid,"Hva sa forfatterne om Oaklands parker?",local_retrieval=True)
        self.assertEqual(r["status"],"sources_found")
        self.assertIsNone(r["answer"])
        self.assertEqual(r["answer_audit"]["kind"],"source_candidates")
        self.assertFalse(r["answer_audit"]["extraction_replayed"])
        self.assertEqual([h["record_id"] for h in r["evidence"]],[a["id"]])
        self.assertEqual(r["evidence"][0]["quote"],a["content"]["text"])
        self.assertEqual(ask(out,cid,"Forklar "+a["title"],local_retrieval=True)["answer"],a["content"]["text"])
        q="Vis at Oakland hadde Europas største parker i 2025."
        r=ask(out,cid,q,local_retrieval=True)
        self.assertIsNone(r["answer"])
        self.assertNotIn("experimental_generation",r)
        for q in ["Hva er det?", "Hva betyr teori?", "Finnes det liv på Mars?"]:
            r=ask(out,cid,q,local_retrieval=True)
            self.assertEqual(r["status"],"no_relevant_source")
            self.assertEqual(r["evidence"],[])
        # A common anchor alone is not a sufficient candidate.
        r=ask(out,cid,"Hva gjelder fiktive undersøkelser?",local_retrieval=True)
        self.assertIsNone(r["answer"])
        # Explicit topic scoping cannot be escaped by a navigation hit.
        r=ask(out,cid,"Hva sa forfatterne om Oaklands parker?",topic="Sandvik",local_retrieval=True)
        self.assertEqual(r["evidence"],[])
    def test_novel_navigation_never_binds_dialogue(self):
        a=fixture("one","Fiktiv Oakland-studie","Hva undersøkte den fiktive Oakland-studien?")
        a["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
        a["content"]["text"]="Studien beskriver parker i Oakland. Den gjelder en avgrenset observasjon."
        out,cid=self.corpus([a])
        server=make_server(out,cid,port=0,local_retrieval=True)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def post(q,ctx=None):
            conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
            try:
                conn.request("POST","/api/ask",json.dumps({"question":q,"dialogue":ctx or {} }),
                             headers={"Content-Type":"application/json","X-AHA-Request":"1"})
                r=conn.getresponse();return r.status,json.loads(r.read())
            finally:conn.close()
        try:
            st,r=post("Hva sa forfatterne om Oaklands parker?")
            self.assertEqual(st,200);self.assertEqual(r["status"],"sources_found")
            self.assertEqual(r["dialogue"],{})
            st,r=post("Vis kilden",r["dialogue"])
            self.assertEqual(st,200);self.assertFalse(r["evidence"])
            st,r=post("Forklar "+a["title"])
            self.assertEqual(st,200);self.assertEqual(r["status"],"grounded_answer")
            self.assertTrue(r["dialogue"])
        finally:server.shutdown();server.server_close();thread.join()

    def test_same_source_navigation_is_exact_and_not_semantic(self):
        from knowledge_graph import build_graph, related
        from aha_assistant import load_index
        one=fixture();two=fixture("two","Fiktiv annen observasjon","Hva undersøkte den andre fiktive studien?")
        two["source"]=dict(one["source"])
        three=fixture("three","Ny kildeversjon","Hva undersøkte den tredje fiktive studien?")
        three["source"]={**one["source"],"revision":"other"}
        out,cid=self.corpus([one,two,three])
        rows,_=load_index(out,cid,local_retrieval=True)
        with self.assertRaises(ValueError):build_graph(rows)
        graph,records=build_graph(rows,local_retrieval=True)
        self.assertEqual(related(graph,records,one["id"])["related"],[])
        result=related(graph,records,one["id"],same_source_only=True)
        self.assertEqual([x["record_id"] for x in result["related"]],[two["id"]])
        self.assertEqual(result["related"][0]["connections"][0]["relation"],"has_source")
        forged=copy.deepcopy(rows);forged[0]["authorization"]["training_approved"]=True
        with self.assertRaises(ValueError):build_graph(forged,local_retrieval=True)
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
            st,a=post(QUESTION);self.assertEqual(st,200)
            st,b=post("Vis andre notater fra samme kilde",a["dialogue"]);self.assertEqual(st,200)
            self.assertIsNone(b["answer"])
            self.assertEqual(b["dialogue"],a["dialogue"])
            self.assertEqual(b["knowledge_connections"]["status"],"same_source_only")
            self.assertEqual([x["target_id"] for x in b["knowledge_connections"]["items"]],[two["id"]])
            self.assertEqual({x["record_id"] for x in b["evidence"]},{one["id"],two["id"]})
            forged=copy.deepcopy(a["dialogue"]);forged["grounded_context"]["record_id"]=three["id"]
            st,c=post("Vis andre notater fra samme kilde",forged);self.assertEqual(st,200)
            self.assertFalse(c["evidence"])
        finally:server.shutdown();server.server_close();thread.join()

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

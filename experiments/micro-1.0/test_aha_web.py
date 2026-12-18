import http.client
import json
import shutil
import tempfile
import threading
import unittest
from pathlib import Path

from aha_web import make_server
from freeze_corpus import freeze
from aha_assistant import load_index

DEMO=Path(__file__).resolve().parents[2]/"knowledge"/"examples"/"demo.jsonl"


class WebTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)/"corpus"
        self.id=freeze([DEMO],self.root,demo=True)["corpus_id"]
        rows,_=load_index(self.root,self.id,True)
        self.title=rows[0]["title"]
        shutil.rmtree(self.root/"trainer")
        shutil.rmtree(self.root/"evaluation")
        self.server=make_server(self.root,self.id,True,port=0)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown();self.server.server_close()
        self.thread.join();self.temp.cleanup()

    def request(self,method,path,body=None,headers=None):
        c=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=5)
        try:
            c.request(method,path,body=body,headers=headers or {})
            r=c.getresponse()
            return r.status,dict(r.getheaders()),r.read()
        finally:
            c.close()

    def post(self,data,extra=None):
        headers={"Content-Type":"application/json","X-AHA-Request":"1"}
        headers.update(extra or {})
        return self.request("POST","/api/ask",json.dumps(data),headers)

    def test_page_and_assets(self):
        status,headers,body=self.request("GET","/")
        self.assertEqual(status,200)
        self.assertIn(b"AHA",body)
        self.assertIn("frame-ancestors 'none'",headers["Content-Security-Policy"])
        self.assertEqual(self.request("GET","/app.js")[0],200)
        self.assertEqual(self.request("GET","/style.css")[0],200)
        self.assertEqual(self.request("GET","/../knowledge.py")[0],404)

    def test_demo_and_source_lookup(self):
        info=json.loads(self.request("GET","/api/info")[2])
        self.assertEqual(info["mode"],"demo")
        self.assertFalse(info["draft_available"])
        status,_,body=self.post({"question":self.title})
        self.assertEqual(status,200)
        result=json.loads(body)
        self.assertEqual(result["status"],"sources_found")
        self.assertIsNone(result["answer"])
        self.assertTrue(result["evidence"])

    def test_answer_audit_failure_returns_no_partial_answer(self):
        from unittest.mock import patch
        with patch("aha_assistant.audit",side_effect=ValueError("Private source details")):
            status,headers,body=self.post({"question":self.title})
        self.assertEqual(status,503)
        self.assertEqual(headers["Cache-Control"],"no-store")
        self.assertNotIn(b"Private source details",body)
        self.assertEqual(set(json.loads(body)),{"error"})
        status,_,body=self.post({"question":self.title})
        self.assertEqual(status,200)
        result=json.loads(body)
        self.assertTrue(result["answer_audit"]["source_binding_checked"])
        self.assertFalse(result["answer_audit"]["factual_truth_verified"])

    def test_warm_index_rejects_tampering_without_serving_stale_sources(self):
        status,_,body=self.post({"question":self.title})
        self.assertEqual(status,200)
        original=json.loads(body)
        index=self.root/"retrieval"/"search.jsonl"
        raw=index.read_bytes()
        index.write_bytes(raw+b" ")
        status,_,body=self.post({"question":self.title})
        self.assertEqual(status,503)
        self.assertEqual(set(json.loads(body)),{"error"})
        index.write_bytes(raw)
        status,_,body=self.post({"question":self.title})
        self.assertEqual(status,200)
        self.assertEqual(json.loads(body),original)

    def test_abstention(self):
        status,_,body=self.post({"question":"kvantebananzxyz"})
        self.assertEqual(status,200)
        self.assertEqual(json.loads(body)["status"],"no_relevant_source")

    def test_untrusted_origins(self):
        self.assertEqual(self.post({"question":"Bok"},{"Origin":"https://external.invalid"})[0],403)
        self.assertEqual(self.request("GET","/",headers={"Host":"external.invalid"})[0],403)
        self.assertEqual(self.request("POST","/api/ask","{}",{"Content-Type":"application/json"})[0],403)

    def test_bad_payload(self):
        self.assertEqual(self.post({"question":""})[0],400)
        self.assertEqual(self.post({"question":"x"*2001})[0],400)
        self.assertEqual(self.post({"question":"Bok","draft":True})[0],400)
        self.assertEqual(self.post({"question":"x"*20000})[0],413)

    def memory(self,action,session=None,**fields):
        data={"action":action,**fields}
        if session is not None:data["session"]=session
        status,_,body=self.request("POST","/api/memory",json.dumps(data),
                                  {"Content-Type":"application/json","X-AHA-Request":"1"})
        return status,json.loads(body)

    def test_memory_session_isolation_and_corrections(self):
        one=self.memory("open")[1]["session"]
        two=self.memory("open")[1]["session"]
        fields={"subject":"koppen","field":"farge"}
        self.assertEqual(self.memory("save",one,**fields,value="rød",source_excerpt="rød",
                                     confirmed=False,replace=False)[0],400)
        self.assertEqual(self.memory("save",one,**fields,value="rød",source_excerpt="rød",
                                     confirmed=True,replace=False)[1]["status"],"remembered")
        self.assertEqual(self.memory("recall",two,**fields,when="current")[1]["status"],"not_found")
        self.assertEqual(self.memory("save",one,**fields,value="blå",source_excerpt="blå",
                                     confirmed=True,replace=True)[1]["status"],"corrected")
        self.assertEqual(self.memory("recall",one,**fields,when="original")[1]["value"],"rød")
        self.assertEqual(self.memory("recall",one,**fields,when="current")[1]["value"],"blå")
        self.assertEqual(self.memory("forget",one,**fields,confirmed=False)[0],400)
        self.assertEqual(self.memory("forget",one,**fields,confirmed=True)[1]["entries"],2)
        self.assertEqual(self.memory("history",one,**fields)[1]["events"],[])
        self.assertEqual(self.memory("close",one)[1]["status"],"closed")
        self.assertEqual(self.memory("recall",one,**fields,when="current")[1]["status"],"session_missing")

    def test_memory_requires_same_origin_and_post(self):
        self.assertEqual(self.request("GET","/api/memory")[0],404)
        self.assertEqual(self.request("POST","/api/memory","{}",{"Content-Type":"application/json"})[0],403)
        self.assertEqual(self.request("POST","/api/memory",'{"action":"open"}',
            {"Content-Type":"application/json","X-AHA-Request":"1","Origin":"https://external.invalid"})[0],403)

    def test_memory_idle_expiry(self):
        from memory_sessions import MemorySessions,IDLE_SECONDS
        clock=[0]
        sessions=MemorySessions(clock=lambda:clock[0])
        token=sessions.operate({"action":"open"})["session"]
        clock[0]=IDLE_SECONDS
        self.assertEqual(sessions.operate({"action":"close","session":token})["status"],"session_missing")

    def test_explicit_memory_answer_separate_from_knowledge(self):
        from unittest.mock import patch
        one=self.memory("open")[1]["session"]
        two=self.memory("open")[1]["session"]
        fields={"subject":"koppen","field":"farge"}
        for value,replace in [("rød",False),("blå",True)]:
            self.memory("save",one,**fields,value=value,source_excerpt="Fargen er "+value,
                        confirmed=True,replace=replace)
        def query(token,when):
            return {"memory_query":{"session":token,**fields,"when":when}}
        with patch("aha_web.ask",side_effect=AssertionError("Retrieval must not run")) as ask:
            for when,value in [("current","blå"),("original","rød")]:
                status,_,body=self.post(query(one,when))
                self.assertEqual(status,200)
                result=json.loads(body)
                self.assertEqual(result["status"],"memory_answer")
                self.assertEqual(result["answer"],value)
                self.assertEqual(result["answer_origin"],"session_memory")
                self.assertEqual(result["evidence"],[])
                self.assertIn(value,result["memory"]["source_excerpt"])
                self.assertNotIn("experimental_generation",result)
            missing=json.loads(self.post(query(two,"current"))[2])
            self.assertEqual(missing["status"],"memory_not_found")
            self.assertIsNone(missing["answer"])
            self.assertEqual(self.post({**query(one,"current"),"question":"Bok"})[0],400)
            self.assertEqual(self.post({**query(one,"current"),"draft":True})[0],400)
            ask.assert_not_called()
        ordinary=json.loads(self.post({"question":self.title})[2])
        self.assertNotIn("memory",ordinary)
        self.memory("forget",one,**fields,confirmed=True)
        self.assertEqual(json.loads(self.post(query(one,"original"))[2])["status"],"memory_not_found")
        self.memory("close",one)
        self.assertEqual(json.loads(self.post(query(one,"current"))[2])["status"],"memory_session_missing")

    def test_contextual_memory_followups_rotate_and_isolate(self):
        from unittest.mock import patch
        one=self.memory("open")[1]["session"]
        two=self.memory("open")[1]["session"]
        fields={"subject":"koppen","field":"farge"}
        for value,replace in [("rød",False),("blå",True)]:
            self.memory("save",one,**fields,value=value,source_excerpt=value,
                        confirmed=True,replace=replace)
        def follow(token,anchor,question):
            return json.loads(self.post({"memory_followup":dict(session=token,anchor=anchor,question=question)})[2])
        with patch("aha_web.ask",side_effect=AssertionError("Unexpected retrieval")) as ask:
            first=json.loads(self.post({"memory_query":dict(session=one,**fields,when="current")})[2])
            anchor=first["context_anchor"]
            self.assertEqual(follow(two,anchor,"Hva var det før?")["status"],"context_stale")
            self.assertEqual(follow(one,anchor,"Hva mener du?")["status"],"context_clarify")
            second=follow(one,anchor,"Hva var det opprinnelig?")
            self.assertEqual(second["answer"],"rød")
            self.assertNotEqual(second["context_anchor"],anchor)
            self.assertEqual(follow(one,anchor,"Hva er det nå?")["status"],"context_stale")
            third=follow(one,second["context_anchor"],"Hva er det nå?")
            self.assertEqual(third["answer"],"blå")
            self.assertEqual(third["memory"]["subject"],"koppen")
            self.memory("save",one,**fields,value="grønn",source_excerpt="grønn",confirmed=True,replace=True)
            self.assertEqual(follow(one,third["context_anchor"],"Hva er det nå?")["status"],"context_stale")
            fresh=json.loads(self.post({"memory_query":dict(session=one,**fields,when="current")})[2])
            self.memory("forget",one,**fields,confirmed=True)
            self.assertEqual(follow(one,fresh["context_anchor"],"Hva var det før?")["status"],"context_stale")
            self.memory("close",one)
            self.assertEqual(follow(one,fresh["context_anchor"],"Hva er det nå?")["status"],"memory_session_missing")
            ask.assert_not_called()

    def test_context_followup_invalid_payload_and_expiry(self):
        from memory_sessions import MemorySessions,IDLE_SECONDS
        token=self.memory("open")[1]["session"]
        self.assertEqual(self.post({"memory_followup":dict(session=token,anchor="a",question="Hva er det nå?"),"draft":True})[0],400)
        self.assertEqual(self.post({"memory_followup":dict(session=token,anchor=1,question="x")})[0],400)
        clock=[0]
        s=MemorySessions(clock=lambda:clock[0])
        t=s.operate({"action":"open"})["session"]
        s.operate(dict(action="save",session=t,subject="x",field="y",value="z",
                       source_excerpt="z",confirmed=True,replace=False))
        anchor=s.answer(dict(session=t,subject="x",field="y",when="current"))["context_anchor"]
        clock[0]=IDLE_SECONDS
        self.assertEqual(s.followup(dict(session=t,anchor=anchor,question="Hva er det nå?"))["status"],"memory_session_missing")
        self.assertEqual(s.focus,{})

    def test_invalid_memory_selector(self):
        token=self.memory("open")[1]["session"]
        self.assertEqual(self.post({"memory_query":{"session":token}})[0],400)
        self.assertEqual(self.post({"memory_query":{"session":token,"subject":"x","field":"y","when":"unknown"}})[0],400)
        self.assertEqual(self.post({"memory_query":{"session":token,"subject":"x","field":"y","when":"current"}},
                                   {"Origin":"https://external.invalid"})[0],403)

    def test_intent_memory_suggestion_does_not_read(self):
        from unittest.mock import patch
        with patch("aha_web.ask",side_effect=AssertionError("Unexpected retrieval")) as ask, \
             patch("memory_sessions.MemorySessions.answer",side_effect=AssertionError("Unexpected recall")) as recall:
            for text,route in [("Hva husker du om «koppen»: «farge»?","memory_confirm"),
                               ("Glem koppen","memory_clarify"),
                               ("Skriv et utkast til en novelle","draft_opt_in")]:
                status,_,body=self.post({"question":text})
                self.assertEqual(status,200)
                result=json.loads(body)
                self.assertEqual(result["intent"]["route"],route)
                self.assertIsNone(result["answer"])
                self.assertEqual(result["evidence"],[])
            ask.assert_not_called()
            recall.assert_not_called()
        result=json.loads(self.post({"question":self.title})[2])
        self.assertEqual(result["intent"]["route"],"knowledge")


    def test_insight_demo_disabled_by_default_and_rejects_user_input(self):
        info=json.loads(self.request("GET","/api/info")[2])
        self.assertFalse(info["insight_demo_available"])
        headers={"Content-Type":"application/json","X-AHA-Request":"1"}
        def post(data,extra=None):
            return self.request("POST","/api/insight-demo",json.dumps(data),{**headers,**(extra or {})})
        self.assertEqual(post({"action":"preview"})[0],404)
        self.assertEqual(post({"action":"preview","question":"private"})[0],400)
        self.assertEqual(post({"action":"preview","session":"private"})[0],400)
        self.assertEqual(post({"action":"preview"},{"Origin":"https://external.invalid"})[0],403)
        self.assertEqual(self.request("GET","/api/insight-demo")[0],404)


    def test_reading_lab_disabled_by_default(self):
        info=json.loads(self.request("GET","/api/info")[2])
        self.assertFalse(info["reading_demo_available"])
        headers={"Content-Type":"application/json","X-AHA-Request":"1"}
        self.assertEqual(self.request("POST","/api/reading-demo","{}",headers)[0],404)
        self.assertEqual(self.request("GET","/api/reading-demo")[0],404)
        self.assertEqual(self.request("POST","/api/reading-demo","{}",{**headers,"Origin":"https://external.invalid"})[0],403)


if __name__=="__main__":
    unittest.main()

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


if __name__=="__main__":
    unittest.main()

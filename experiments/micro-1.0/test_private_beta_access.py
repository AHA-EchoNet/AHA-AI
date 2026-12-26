import base64
import hashlib
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from aha_web import make_server
from freeze_corpus import freeze
from private_beta_access import PrivateBetaAccess, provision, USERNAME

DEMO=Path(__file__).resolve().parents[2]/"knowledge"/"examples"/"demo.jsonl"
HOST="aha.example.invalid"
ORIGIN="https://"+HOST
PASSWORD="a"*64
ACCESS=PrivateBetaAccess(HOST,hashlib.sha256(PASSWORD.encode()).hexdigest())


def authorization(password=PASSWORD,user=USERNAME):
    return "Basic "+base64.b64encode((user+":"+password).encode()).decode()


class AccessConfigTests(unittest.TestCase):
    def test_provision_random_local_credential_and_exclusive_files(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            cfg=root/"config.json"
            cred=root/"credential"
            provision(HOST,cfg,cred)
            username,password=cred.read_text().splitlines()
            self.assertEqual(username,USERNAME)
            self.assertRegex(password,r"^[0-9a-f]{64}$")
            self.assertNotIn(password,cfg.read_text())
            self.assertEqual(cfg.stat().st_mode&0o777,0o600)
            self.assertEqual(cred.stat().st_mode&0o777,0o600)
            self.assertEqual(PrivateBetaAccess.load(cfg).host,HOST)
            with self.assertRaises(FileExistsError):
                provision(HOST,cfg,cred)
            cfg.chmod(0o644)
            with self.assertRaises(ValueError):
                PrivateBetaAccess.load(cfg)

    def test_reject_git_paths_symlinks_and_malformed_config(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            cfg=root/"config"
            provision(HOST,cfg,root/"credential")
            link=root/"link"
            link.symlink_to(cfg)
            with self.assertRaises(ValueError):
                PrivateBetaAccess.load(link)
            (root/".git").mkdir()
            with self.assertRaises(ValueError):
                PrivateBetaAccess.load(cfg)
            with self.assertRaises(ValueError):
                provision(HOST,root/"other",root/"other-secret")
        for host in ("localhost","127.0.0.1","https://aha.example.invalid","aha.example.invalid:443","x.localhost"):
            with self.assertRaises(ValueError):
                PrivateBetaAccess(host,"a"*64)


class BetaHttpTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/"corpus"
        self.cid=freeze([DEMO],self.root,demo=True)["corpus_id"]
        self.server=make_server(self.root,self.cid,True,port=0,beta_access=ACCESS)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.addCleanup(self.stop)

    def stop(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def request(self,method,path,data=None,*,auth=True,extra=None):
        headers={"Host":HOST}
        if auth:
            headers["Authorization"]=authorization()
        if method=="POST":
            headers.update({"Origin":ORIGIN,"Content-Type":"application/json","X-AHA-Request":"1"})
        headers.update(extra or {})
        c=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=5)
        try:
            c.request(method,path,json.dumps(data) if data is not None else None,headers)
            r=c.getresponse()
            return r.status,dict(r.getheaders()),r.read()
        finally:
            c.close()

    def test_all_get_routes_require_access(self):
        self.assertEqual(self.server.server_address[0],"127.0.0.1")
        for path in ("/","/app.js","/style.css","/api/info","/unknown"):
            status,headers,body=self.request("GET",path,auth=False)
            self.assertEqual(status,401)
            self.assertIn("Basic",headers["WWW-Authenticate"])
            self.assertEqual(headers["Cache-Control"],"no-store")
            self.assertNotIn(self.cid.encode(),body)
        info=json.loads(self.request("GET","/api/info")[2])
        self.assertEqual(info["access_mode"],"private_beta")
        self.assertFalse(info["draft_available"])
        self.assertEqual(self.request("GET","/")[0],200)

    def test_bad_auth_and_forwarding_headers_do_not_bypass(self):
        for auth in ("Bearer "+PASSWORD,"Basic invalid@@",authorization("b"*64),authorization(user="other")):
            self.assertEqual(self.request("GET","/api/info",extra={"Authorization":auth})[0],401)
        self.assertEqual(self.request("GET","/api/info",auth=False,extra={
            "X-Forwarded-User":USERNAME,"X-Forwarded-Proto":"https"})[0],401)
        self.assertEqual(self.request("GET","/api/info",extra={
            "Host":"localhost:"+str(self.server.server_port),"X-Forwarded-Host":HOST})[0],403)

    def test_post_requires_credentials_exact_origin_and_request_header(self):
        with patch("aha_web.ask",side_effect=AssertionError("No unauthorized search")) as ask, \
             patch("memory_sessions.MemorySessions.operate",side_effect=AssertionError("No unauthorized memory")) as memory:
            for path,data in (("/api/ask",{"question":"Bok"}),("/api/memory",{"action":"open"}),
                             ("/api/reading-demo",{}),("/api/insight-demo",{})):
                self.assertEqual(self.request("POST",path,data,auth=False)[0],401)
                for extra in ({"Origin":"null"},{"Origin":"http://"+HOST},
                              {"Origin":"https://external.invalid"},{"Origin":""},{"X-AHA-Request":"0"}):
                    self.assertEqual(self.request("POST",path,data,extra=extra)[0],403)
            ask.assert_not_called()
            memory.assert_not_called()

    def test_authenticated_search_and_memory_remain_separate(self):
        status,_,body=self.request("POST","/api/ask",{"question":"Bok"})
        self.assertEqual(status,200)
        self.assertTrue(json.loads(body)["answer_audit"]["synthetic_demo"])
        status,_,body=self.request("POST","/api/memory",{"action":"open"})
        self.assertEqual(status,200)
        token=json.loads(body)["session"]
        self.assertEqual(self.request("POST","/api/memory",{"action":"close","session":token},auth=False)[0],401)
        self.assertEqual(self.request("POST","/api/memory",{"action":"close","session":token})[0],200)
        self.assertEqual(self.request("POST","/api/reading-demo",{})[0],404)

    def test_https_proxy_hop_with_verified_test_certificate(self):
        # Test-only proxy fixture, never deployed or offered as a production proxy.
        import ssl
        import subprocess
        from http.server import BaseHTTPRequestHandler, HTTPServer
        root=Path(self.tmp.name)
        cert,key=root/"test-cert.pem",root/"test-key.pem"
        subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes",
                        "-keyout",str(key),"-out",str(cert),"-days","1",
                        "-subj","/CN=127.0.0.1","-addext","subjectAltName=IP:127.0.0.1"],
                       check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        upstream=self.server.server_port

        class Proxy(BaseHTTPRequestHandler):
            def log_message(self,*args):
                pass
            def forward(self):
                length=int(self.headers.get("Content-Length","0"))
                body=self.rfile.read(length) if length else None
                headers={k:v for k,v in self.headers.items() if k.lower() in
                         ("host","authorization","origin","content-type","x-aha-request")}
                c=http.client.HTTPConnection("127.0.0.1",upstream,timeout=5)
                try:
                    c.request(self.command,self.path,body=body,headers=headers)
                    r=c.getresponse()
                    data=r.read()
                    self.send_response(r.status)
                    for k,v in r.getheaders():
                        if k.lower() not in ("server","date","connection","transfer-encoding"):
                            self.send_header(k,v)
                    self.end_headers()
                    self.wfile.write(data)
                finally:
                    c.close()
            do_GET=forward
            do_POST=forward

        with HTTPServer(("127.0.0.1",0),Proxy) as proxy:
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.minimum_version=ssl.TLSVersion.TLSv1_2
            ctx.load_cert_chain(cert,key)
            proxy.socket=ctx.wrap_socket(proxy.socket,server_side=True)
            thread=threading.Thread(target=proxy.serve_forever,daemon=True)
            thread.start()
            try:
                trust=ssl.create_default_context(cafile=str(cert))
                def request(method,path,headers,data=None):
                    c=http.client.HTTPSConnection("127.0.0.1",proxy.server_port,context=trust,timeout=5)
                    try:
                        c.request(method,path,json.dumps(data) if data is not None else None,headers)
                        r=c.getresponse()
                        return r.status,r.read()
                    finally:
                        c.close()
                self.assertEqual(request("GET","/api/info",{"Host":HOST})[0],401)
                headers={"Host":HOST,"Authorization":authorization()}
                status,body=request("GET","/api/info",headers)
                self.assertEqual(status,200)
                self.assertEqual(json.loads(body)["access_mode"],"private_beta")
                post={**headers,"Origin":ORIGIN,"X-AHA-Request":"1","Content-Type":"application/json"}
                self.assertEqual(request("POST","/api/ask",post,{"question":"Bok"})[0],200)
                self.assertEqual(request("POST","/api/ask",{**post,"Origin":"https://elsewhere.invalid"},
                                         {"question":"Bok"})[0],403)
            finally:
                proxy.shutdown()
                thread.join()

    def test_demo_label_alone_cannot_admit_other_data(self):
        root=Path(self.tmp.name)
        rows=[json.loads(line) for line in DEMO.read_text().splitlines()]
        rows[0]["content"]["example"]="Different fictional fixture"
        alternate=root/"alternate.jsonl"
        alternate.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows))
        out=root/"alternate"
        cid=freeze([alternate],out,demo=True)["corpus_id"]
        with self.assertRaisesRegex(ValueError,"bundled demo fixture"):
            make_server(out,cid,True,port=0,beta_access=ACCESS)

    def form_login(self, password=PASSWORD, origin=ORIGIN):
        from urllib.parse import urlencode
        c=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=5)
        try:
            c.request("POST","/login",urlencode(dict(username=USERNAME,password=password)),
                      {"Host":HOST,"Origin":origin,"Content-Type":"application/x-www-form-urlencoded"})
            r=c.getresponse()
            return r.status,dict(r.getheaders()),r.read()
        finally:
            c.close()

    def test_explicit_login_requires_exact_origin_and_secret(self):
        status,headers,body=self.request("GET","/login",auth=False)
        self.assertEqual(status,200)
        self.assertIn(b'name="password"',body)
        self.assertIn("form-action 'self'",headers["Content-Security-Policy"])
        self.assertEqual(headers["Referrer-Policy"],"same-origin")
        _,protected,_=self.request("GET","/api/info")
        self.assertEqual(protected["Referrer-Policy"],"no-referrer")
        for password,origin in (("b"*64,ORIGIN),(PASSWORD,"https://elsewhere.invalid"),(PASSWORD,"null")):
            status,headers,_=self.form_login(password,origin)
            self.assertEqual(status,403)
            self.assertNotIn("Set-Cookie",headers)
        self.assertEqual(self.request("GET","/api/info",auth=False)[0],401)

    def test_form_cookie_logout_and_memory_invalidation(self):
        status,headers,_=self.form_login()
        self.assertEqual(status,303)
        self.assertEqual(headers["Location"],"/")
        cookie=headers["Set-Cookie"].split(";")[0]
        extra={"Cookie":cookie}
        status,_,body=self.request("GET","/api/info",auth=False,extra=extra)
        self.assertEqual(status,200)
        self.assertTrue(json.loads(body)["browser_session"])
        status,_,body=self.request("POST","/api/memory",{"action":"open"},auth=False,extra=extra)
        self.assertEqual(status,200)
        token=json.loads(body)["session"]
        self.assertEqual(self.request("POST","/api/logout",{},auth=False,
                         extra={**extra,"Origin":"https://elsewhere.invalid"})[0],403)
        self.assertEqual(self.request("GET","/api/info",auth=False,extra=extra)[0],200)
        status,headers,_=self.request("POST","/api/logout",{},auth=False,extra=extra)
        self.assertEqual(status,200)
        self.assertIn("Max-Age=0",headers["Set-Cookie"])
        self.assertEqual(self.request("GET","/api/info",auth=False,extra=extra)[0],401)
        status,_,body=self.request("POST","/api/memory",{"action":"close","session":token})
        self.assertEqual(status,200)
        self.assertEqual(json.loads(body)["status"],"session_missing")
        self.assertEqual(self.request("POST","/api/logout",{})[0],403)

    def test_new_login_revokes_old_cookie(self):
        _,h1,_=self.form_login()
        _,h2,_=self.form_login()
        c1,c2=[h["Set-Cookie"].split(";")[0] for h in (h1,h2)]
        self.assertNotEqual(c1,c2)
        self.assertEqual(self.request("GET","/api/info",auth=False,extra={"Cookie":c1})[0],401)
        self.assertEqual(self.request("GET","/api/info",auth=False,extra={"Cookie":c2})[0],200)

    def test_beta_rejects_model_and_unapproved_modes(self):
        for kwargs in (dict(allow_demo=False),dict(allow_demo=True,predict=lambda _:None),
                       dict(allow_demo=True,reading_demo=True),dict(allow_demo=True,insight_demo_root="missing")):
            with self.assertRaises(ValueError):
                make_server(self.root,self.cid,port=0,beta_access=ACCESS,**kwargs)


if __name__=="__main__":
    unittest.main()

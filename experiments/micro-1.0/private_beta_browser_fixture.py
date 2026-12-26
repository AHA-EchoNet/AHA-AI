"""CI-only HTTPS browser fixture. Never use as a deployed reverse proxy."""
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import http.client
from pathlib import Path
import ssl
import threading
from tempfile import TemporaryDirectory

from aha_web import make_server, MAX_BODY
from freeze_corpus import freeze
from private_beta_access import PrivateBetaAccess

HOST = "aha-beta.test"
PASSWORD = "b" * 64  # public fictional CI credential
DEMO = Path(__file__).resolve().parents[2]/"knowledge"/"examples"/"demo.jsonl"


def run(cert, key):
    with TemporaryDirectory() as td:
        root = Path(td)/"corpus"
        cid = freeze([DEMO],root,demo=True)["corpus_id"]
        access = PrivateBetaAccess(HOST,hashlib.sha256(PASSWORD.encode()).hexdigest())
        with make_server(root,cid,True,port=0,beta_access=access) as backend:
            class Proxy(BaseHTTPRequestHandler):
                def setup(self):
                    super().setup()
                    self.connection.settimeout(10)

                def log_message(self,*args):
                    pass

                def forward(self):
                    allowed=("Host","Authorization","Origin","Content-Type","X-AHA-Request","Cookie")
                    if (self.headers.get_all("Host")!=[HOST] or
                            any(len(self.headers.get_all(k,[]))>1 for k in (*allowed,"Content-Length"))
                            or self.headers.get("Transfer-Encoding")):
                        self.send_error(400)
                        return
                    try:
                        size=int(self.headers.get("Content-Length","0"))
                    except ValueError:
                        self.send_error(400)
                        return
                    if not 0<=size<=MAX_BODY:
                        self.send_error(413)
                        return
                    body=self.rfile.read(size) if size else None
                    headers={k:self.headers[k] for k in allowed if k in self.headers}
                    c=http.client.HTTPConnection("127.0.0.1",backend.server_port,timeout=10)
                    try:
                        c.request(self.command,self.path,body=body,headers=headers)
                        response=c.getresponse()
                        data=response.read()
                        self.send_response(response.status)
                        for k,v in response.getheaders():
                            if k.lower() not in ("server","date","connection","transfer-encoding"):
                                self.send_header(k,v)
                        self.end_headers()
                        self.wfile.write(data)
                    finally:
                        c.close()
                do_GET=forward
                do_POST=forward

            with HTTPServer(("127.0.0.1",443),Proxy) as proxy:
                ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                ctx.minimum_version=ssl.TLSVersion.TLSv1_2
                ctx.load_cert_chain(cert,key)
                proxy.socket=ctx.wrap_socket(proxy.socket,server_side=True)
                thread=threading.Thread(target=backend.serve_forever,daemon=True)
                thread.start()
                try:
                    print("Synthetic HTTPS fixture ready",flush=True)
                    proxy.serve_forever()
                finally:
                    backend.shutdown()
                    thread.join()


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("cert",type=Path)
    p.add_argument("key",type=Path)
    a=p.parse_args()
    run(a.cert,a.key)

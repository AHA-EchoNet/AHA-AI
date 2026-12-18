"""FM 10.1: authenticated same-device consultation server; never bind to public interfaces."""
import argparse
import hmac
import json
import re
import secrets
from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from fm_consultation import analyze,load_specialist,unique_pairs,reject_constant

PATH="/api/fm/consultation"
MAX_BODY=128000
TOKEN_PATTERN=re.compile(r"[a-f0-9]{64}\Z")

def trusted_origin(origin):
    if not isinstance(origin,str) or not origin or len(origin)>512 or any(c.isspace() for c in origin):
        raise ValueError("Exact trusted page origin required")
    u=urlsplit(origin)
    if u.scheme not in ("http","https") or not u.hostname or u.username or u.password or u.path or u.query or u.fragment:
        raise ValueError("Specify origin only, without a path")
    if u.scheme=="http" and u.hostname not in ("127.0.0.1","localhost"):
        raise ValueError("Non-loopback page origins require HTTPS")
    # Enforce a valid port; require the exact serialized browser origin.
    port=u.port
    if origin!=u.scheme+"://"+u.netloc or u.netloc!=u.netloc.lower() or port in (80 if u.scheme=="http" else 443,):
        raise ValueError("Use the browser's exact origin")
    return origin

class LocalServer(HTTPServer):
    def get_request(self):
        sock,addr=super().get_request();sock.settimeout(5);return sock,addr

def make_server(origin,token,predict=None,*,port=8766):
    origin=trusted_origin(origin)
    if not isinstance(token,str) or not TOKEN_PATTERN.fullmatch(token):
        raise ValueError("Invalid temporary token")
    class Handler(BaseHTTPRequestHandler):
        protocol_version="HTTP/1.0"
        def log_message(self,*args):pass
        def setup(self):
            super().setup()
        def one(self,key):
            values=self.headers.get_all(key,[])
            return values[0] if len(values)==1 else None
        def origin_ok(self):
            return self.one("Origin")==origin and self.one("Host")=="127.0.0.1:"+str(self.server.server_port)
        def reply(self,status,data=None,*,preflight=False):
            raw=b"" if data is None else json.dumps(data,ensure_ascii=False,allow_nan=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Type","application/json; charset=utf-8")
            self.send_header("Content-Length",str(len(raw)))
            self.send_header("Vary","Origin, Access-Control-Request-Method, Access-Control-Request-Headers")
            if self.origin_ok():
                self.send_header("Access-Control-Allow-Origin",origin)
                if preflight:
                    self.send_header("Access-Control-Allow-Methods","POST")
                    self.send_header("Access-Control-Allow-Headers","Authorization, Content-Type")
                    self.send_header("Access-Control-Max-Age","0")
                    if self.one("Access-Control-Request-Private-Network")=="true":
                        self.send_header("Access-Control-Allow-Private-Network","true")
            self.end_headers()
            if raw:self.wfile.write(raw)
        def deny(self,status):
            self.reply(status,{"error":"Local consultation rejected"})
        def do_OPTIONS(self):
            if self.path!=PATH:return self.deny(404)
            if not self.origin_ok():return self.deny(403)
            requested=self.one("Access-Control-Request-Headers")
            headers=set(x.strip().lower() for x in (requested or "").split(","))
            if self.one("Access-Control-Request-Method")!="POST" or headers!={"authorization","content-type"}:
                return self.deny(403)
            self.reply(204,preflight=True)
        def do_POST(self):
            if self.path!=PATH:return self.deny(404)
            if not self.origin_ok():return self.deny(403)
            auth=self.one("Authorization") or ""
            if not auth.isascii() or not hmac.compare_digest(auth,"Bearer "+token):return self.deny(401)
            if self.one("Content-Type")!="application/json" or self.headers.get_all("Transfer-Encoding"):
                return self.deny(415)
            length=self.one("Content-Length")
            if length is None or not re.fullmatch(r"[0-9]{1,7}",length):return self.deny(411)
            size=int(length)
            if not 0<size<=MAX_BODY:return self.deny(413)
            try:
                raw=self.rfile.read(size)
                if len(raw)!=size:raise ValueError("Incomplete body")
                packet=json.loads(raw,object_pairs_hook=unique_pairs,parse_constant=reject_constant)
                result=analyze(packet,predict)
            except (ValueError,TypeError,KeyError,UnicodeError,OverflowError,RecursionError,TimeoutError):
                return self.deny(400)
            except Exception:
                return self.deny(500)
            self.reply(200,result)
        def do_GET(self):self.deny(405)
        def do_HEAD(self):self.deny(405)
        def do_PUT(self):self.deny(405)
        def do_DELETE(self):self.deny(405)
        def do_PATCH(self):self.deny(405)
    return LocalServer(("127.0.0.1",port),Handler)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin",required=True,help="Exact trusted FM browser origin (no path)")
    parser.add_argument("--checkpoint",type=Path,help="Optional local 9.4 research specialist weights")
    a=parser.parse_args()
    predictor=load_specialist(a.checkpoint) if a.checkpoint else None
    token=secrets.token_hex(32)
    with make_server(a.origin,token,predictor) as server:
        print("Local AHA: http://127.0.0.1:8766",flush=True)
        print("Trusted origin: "+a.origin,flush=True)
        print("Temporary access token (keep private): "+token,flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass

if __name__=="__main__":main()

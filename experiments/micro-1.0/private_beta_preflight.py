"""Operator-side read-only verification of a configured synthetic beta endpoint.

Never deploys or changes networking, never prints credentials or response bodies.
A passing result does not prove private network membership or physical iPad access.
"""
import argparse
import base64
import hashlib
import hmac
import http.client
import json
import os
from pathlib import Path
import ssl
import stat

from private_beta_access import PrivateBetaAccess, private_path, USERNAME, HEX
from alpha_launch import CORPUS_ID

MAX_RESPONSE=65536


def load_credential(path,access):
    p=private_path(path)
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        info=os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode)!=0o600 or info.st_size>256:
            raise ValueError("Private credential file required")
        raw=f.read(257)
    if len(raw)>256:
        raise ValueError("Oversized credential")
    parts=raw.decode("ascii").splitlines()
    if len(parts)!=2 or parts[0]!=USERNAME or not HEX.fullmatch(parts[1]):
        raise ValueError("Invalid credential format")
    if not hmac.compare_digest(hashlib.sha256(parts[1].encode()).hexdigest(),access._digest):
        raise ValueError("Credential does not match configuration")
    return "Basic "+base64.b64encode((parts[0]+":"+parts[1]).encode()).decode()


def probe(access,authorization,*,connect=http.client.HTTPSConnection):
    ctx=ssl.create_default_context()
    ctx.minimum_version=ssl.TLSVersion.TLSv1_2

    def request(method,path,headers,body=None):
        c=connect(access.host,443,context=ctx,timeout=10)
        try:
            c.request(method,path,body=body,headers=headers)
            r=c.getresponse()
            raw=r.read(MAX_RESPONSE+1)
            if len(raw)>MAX_RESPONSE:
                raise ValueError("Oversized response")
            if r.getheader("Cache-Control")!="no-store":
                raise ValueError("Missing no-store")
            return r.status,r.getheader("WWW-Authenticate",""),raw
        finally:
            c.close()

    for path in ("/","/api/info","/app.js","/style.css"):
        status,challenge,_=request("GET",path,{})
        if status!=401 or not challenge.startswith("Basic "):
            raise ValueError("Unauthenticated resource not protected")
    auth={"Authorization":authorization}
    status,_,raw=request("GET","/api/info",auth)
    if status!=200:
        raise ValueError("Authenticated info failed")
    info=json.loads(raw)
    if (info.get("corpus_id")!=CORPUS_ID or info.get("mode")!="demo"
            or info.get("access_mode")!="private_beta"
            or any(info.get(k) is not False for k in
                   ("draft_available","reading_demo_available","insight_demo_available"))):
        raise ValueError("Unexpected beta capabilities")
    # Negative requests only; no conversation or memory state is created.
    post={**auth,"Origin":"https://unrelated.invalid","X-AHA-Request":"1","Content-Type":"application/json"}
    status,_,_=request("POST","/api/ask",post,'{"question":"syntetisk kontroll"}')
    if status!=403:
        raise ValueError("Cross-origin request not denied")
    return dict(format="aha-beta-operator-preflight-v1",https_certificate_checked=True,
                anonymous_resources_denied=4,authenticated_info=True,cross_origin_denied=True,
                bundled_demo_only=True,private_network_verified=False,
                physical_ipad_verified=False,deployment_changed=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("config",type=Path)
    p.add_argument("credential",type=Path)
    p.add_argument("--confirm-configured-endpoint",action="store_true",required=True)
    a=p.parse_args()
    try:
        access=PrivateBetaAccess.load(a.config)
        result=probe(access,load_credential(a.credential,access))
        print(json.dumps(result,sort_keys=True))
    except Exception as exc:
        p.exit(1,"Beta preflight blocked: "+type(exc).__name__+"\n")


if __name__=="__main__":
    main()

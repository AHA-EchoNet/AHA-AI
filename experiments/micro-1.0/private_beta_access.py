"""Opt-in single-operator access gate behind a private HTTPS reverse proxy.

This is not an account service. The backend stays on loopback. A trusted
operator must provision TLS and a private network policy separately.
"""
import base64
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import stat

FORMAT = "aha-private-beta-access-v1"
USERNAME = "aha-beta"
HEX = re.compile(r"[0-9a-f]{64}")
HOST = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+")
CHALLENGE = 'Basic realm="AHA private beta", charset="UTF-8"'


def private_path(path):
    p = Path(path)
    if p.is_symlink():
        raise ValueError("Private path cannot be a symlink")
    parent = p.parent.resolve(strict=True)
    if any((d/".git").exists() for d in (parent,*parent.parents)):
        raise ValueError("Access files must be outside Git")
    return parent/p.name


def write_new(path, text):
    p = private_path(path)
    fd = os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"w",encoding="utf-8") as f:
        f.write(text)


class PrivateBetaAccess:
    def __init__(self, host, credential_sha256):
        if (not isinstance(host,str) or len(host)>253 or not HOST.fullmatch(host)
                or host.endswith(".localhost") or host.split(".")[-1].isdigit()):
            raise ValueError("Expected dedicated HTTPS DNS hostname")
        if not isinstance(credential_sha256,str) or not HEX.fullmatch(credential_sha256):
            raise ValueError("Expected credential SHA-256")
        self.host=host
        self.origin="https://"+host
        self._digest=credential_sha256

    @classmethod
    def load(cls,path):
        p=private_path(path)
        fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,"rb") as f:
            info=os.fstat(f.fileno())
            if not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode)!=0o600 or info.st_size>4096:
                raise ValueError("Expected private regular config with mode 0600")
            raw=f.read(4097)
        if len(raw)>4096:
            raise ValueError("Oversized config")
        cfg=json.loads(raw)
        if set(cfg)!={"format","host","credential_sha256"} or cfg["format"]!=FORMAT:
            raise ValueError("Unexpected beta configuration")
        return cls(cfg["host"],cfg["credential_sha256"])

    def permitted_origin(self,headers,method):
        hosts=headers.get_all("Host",[])
        origins=headers.get_all("Origin",[])
        # Never trust a client-supplied forwarding header as identity or origin.
        return (hosts==[self.host] and
                (origins==[self.origin] if method=="POST" else origins in ([],[self.origin])))

    def authenticated(self,headers):
        values=headers.get_all("Authorization",[])
        if len(values)!=1:
            return False
        scheme,sep,value=values[0].partition(" ")
        if scheme.lower()!="basic" or not sep or len(value)>128:
            return False
        try:
            raw=base64.b64decode(value,validate=True).decode("ascii")
        except (ValueError,UnicodeError):
            return False
        user,colon,password=raw.partition(":")
        if user!=USERNAME or not colon or not HEX.fullmatch(password):
            return False
        return hmac.compare_digest(hashlib.sha256(password.encode("ascii")).hexdigest(),self._digest)


def provision(host, config, credential):
    # Generate locally; never print, log or commit the password.
    password=secrets.token_hex(32)
    access=PrivateBetaAccess(host,hashlib.sha256(password.encode("ascii")).hexdigest())
    config,credential=private_path(config),private_path(credential)
    if config==credential or config.exists() or credential.exists():
        raise FileExistsError("New private access files required")
    write_new(credential,USERNAME+"\n"+password+"\n")
    try:
        write_new(config,json.dumps(dict(format=FORMAT,host=access.host,
            credential_sha256=access._digest),indent=2)+"\n")
    except Exception:
        credential.unlink()
        raise


if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("host")
    p.add_argument("config",type=Path)
    p.add_argument("credential",type=Path)
    a=p.parse_args()
    try:
        provision(a.host,a.config,a.credential)
        print("Private access files created; read credential locally.")
    except Exception as exc:
        p.exit(1,"Access provisioning blocked: "+type(exc).__name__+"\n")

"""Single browser session for the restricted synthetic beta, in memory only."""
import hashlib
import hmac
import secrets
import time
from private_beta_access import USERNAME, HEX

COOKIE = "__Host-aha-beta"
LIFETIME = 1800
LOGIN_HTML = """<!doctype html><html lang="nb"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AHA privat beta</title></head><body><main><h1>AHA privat beta</h1>
<p>Kun syntetiske testdata. Bruk adgangsnøkkelen fra lokal klargjøring.</p>
<form method="post" action="/login">
<label>Brukernavn <input name="username" autocomplete="username" required></label>
<label>Adgangsnøkkel <input type="password" name="password" autocomplete="current-password" required maxlength="64"></label>
<button type="submit">Logg inn</button></form></main></body></html>"""


class BrowserLogin:
    def __init__(self,access,clear_memory,clock=time.monotonic):
        self.access=access
        self.clear_memory=clear_memory
        self.clock=clock
        self.digest=None
        self.deadline=0

    def revoke(self):
        self.digest=None
        self.deadline=0
        self.clear_memory()

    def expire(self):
        if self.digest is not None and self.clock()>=self.deadline:
            self.revoke()

    def login(self,username,password):
        self.expire()
        if (username!=USERNAME or not isinstance(password,str) or not HEX.fullmatch(password)
                or not hmac.compare_digest(hashlib.sha256(password.encode()).hexdigest(),self.access._digest)):
            return None
        self.revoke()
        token=secrets.token_hex(32)
        self.digest=hashlib.sha256(token.encode()).hexdigest()
        self.deadline=self.clock()+LIFETIME
        return self.cookie(token,LIFETIME)

    def authorized(self,headers):
        self.expire()
        values=headers.get_all("Cookie",[])
        if len(values)!=1 or len(values[0])>4096 or self.digest is None:
            return False
        matches=[]
        for part in values[0].split(";"):
            name,sep,value=part.strip().partition("=")
            if name==COOKIE:
                matches.append(value if sep else "")
        return (len(matches)==1 and bool(HEX.fullmatch(matches[0]))
                and hmac.compare_digest(hashlib.sha256(matches[0].encode()).hexdigest(),self.digest))

    @staticmethod
    def cookie(token,max_age):
        return f"{COOKIE}={token}; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age={max_age}"

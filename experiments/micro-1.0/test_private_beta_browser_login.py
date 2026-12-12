import hashlib
from email.message import Message
import unittest
from private_beta_access import PrivateBetaAccess, USERNAME
from private_beta_browser_login import BrowserLogin, COOKIE, LIFETIME


class BrowserLoginTests(unittest.TestCase):
    def setUp(self):
        self.clock=[0]
        self.clears=[]
        self.password="a"*64
        access=PrivateBetaAccess("aha.example.invalid",hashlib.sha256(self.password.encode()).hexdigest())
        self.login=BrowserLogin(access,lambda:self.clears.append(True),clock=lambda:self.clock[0])

    def headers(self,value):
        h=Message()
        h["Cookie"]=value
        return h

    def test_invalid_credentials_do_not_open_session(self):
        self.assertIsNone(self.login.login(USERNAME,"b"*64))
        self.assertIsNone(self.login.login("other",self.password))
        self.assertIsNone(self.login.login(USERNAME,None))
        self.assertEqual(self.clears,[])

    def test_secure_cookie_rotation_and_revocation(self):
        first=self.login.login(USERNAME,self.password)
        for flag in ("Secure","HttpOnly","SameSite=Strict","Path=/","Max-Age=1800"):
            self.assertIn(flag,first)
        self.assertTrue(first.startswith(COOKIE+"="))
        h=self.headers(first.split(";")[0])
        self.assertTrue(self.login.authorized(h))
        second=self.login.login(USERNAME,self.password)
        self.assertFalse(self.login.authorized(h))
        h2=self.headers(second.split(";")[0])
        self.assertTrue(self.login.authorized(h2))
        self.login.revoke()
        self.assertFalse(self.login.authorized(h2))
        self.assertEqual(len(self.clears),3)

    def test_expiry_and_duplicate_cookie_fail_closed(self):
        value=self.login.login(USERNAME,self.password).split(";")[0]
        h=self.headers(value)
        self.assertTrue(self.login.authorized(h))
        self.assertFalse(self.login.authorized(self.headers(value+"; "+value)))
        duplicate=self.headers(value)
        duplicate["Cookie"]=value
        self.assertFalse(self.login.authorized(duplicate))
        self.clock[0]=LIFETIME
        self.assertFalse(self.login.authorized(h))
        self.assertEqual(len(self.clears),2)
        self.assertIsNone(self.login.digest)


if __name__=="__main__":
    unittest.main()

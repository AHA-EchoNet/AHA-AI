import hashlib
import json
from pathlib import Path
import ssl
from tempfile import TemporaryDirectory
import unittest

from private_beta_access import PrivateBetaAccess,provision
from private_beta_preflight import load_credential,probe
from alpha_launch import CORPUS_ID


class PreflightTests(unittest.TestCase):
    def test_local_credential_is_bound_and_private(self):
        with TemporaryDirectory() as td:
            cfg,cred=Path(td)/"cfg",Path(td)/"cred"
            provision("aha.example.invalid",cfg,cred)
            access=PrivateBetaAccess.load(cfg)
            self.assertTrue(load_credential(cred,access).startswith("Basic "))
            with self.assertRaises(ValueError):
                load_credential(cred,PrivateBetaAccess(access.host,"0"*64))
            cred.chmod(0o644)
            with self.assertRaises(ValueError):
                load_credential(cred,access)

    def exercise(self,change=None):
        access=PrivateBetaAccess("aha.example.invalid",hashlib.sha256(b"b"*64).hexdigest())
        calls=[]
        info=dict(corpus_id=CORPUS_ID,mode="demo",access_mode="private_beta",
                  draft_available=False,reading_demo_available=False,insight_demo_available=False)
        answers=[(401,{"Cache-Control":"no-store","WWW-Authenticate":"Basic realm=fixture"},b"{}") for _ in range(4)]
        answers += [(200,{"Cache-Control":"no-store"},json.dumps(info).encode()),
                    (403,{"Cache-Control":"no-store"},b"{}")]
        if change:
            change(answers)
        test=self
        class Connection:
            def __init__(self,host,port,context,timeout):
                test.assertEqual((host,port),("aha.example.invalid",443))
                test.assertTrue(context.check_hostname)
                test.assertEqual(context.verify_mode,ssl.CERT_REQUIRED)
                test.assertGreaterEqual(context.minimum_version,ssl.TLSVersion.TLSv1_2)
            def request(self,method,path,body,headers):
                calls.append((method,path,headers,body))
                self.status,self.headers,self.raw=answers.pop(0)
            def getresponse(self):
                return self
            def getheader(self,k,default=None):
                return self.headers.get(k,default)
            def read(self,n):
                return self.raw[:n]
            def close(self):
                pass
        result=probe(access,"Basic fictional",connect=Connection)
        self.assertEqual(len(calls),6)
        self.assertTrue(all("Authorization" not in call[2] for call in calls[:4]))
        self.assertEqual(calls[-1][2]["Origin"],"https://unrelated.invalid")
        self.assertFalse(result["physical_ipad_verified"])
        self.assertFalse(result["private_network_verified"])
        return result

    def test_success_without_network_or_mutation(self):
        self.assertEqual(self.exercise()["anonymous_resources_denied"],4)

    def test_fail_closed_on_redirect_public_assets_cache_or_wrong_corpus(self):
        for change in (
            lambda a:a.__setitem__(0,(302,{"Cache-Control":"no-store"},b"")),
            lambda a:a.__setitem__(1,(200,{"Cache-Control":"no-store"},b"")),
            lambda a:a.__setitem__(2,(401,{"WWW-Authenticate":"Basic realm=fixture"},b"")),
            lambda a:a.__setitem__(4,(200,{"Cache-Control":"no-store"},b'{"corpus_id":"different"}')),
            lambda a:a.__setitem__(5,(200,{"Cache-Control":"no-store"},b"{}")),
        ):
            with self.assertRaises(ValueError):
                self.exercise(change)


if __name__=="__main__":
    unittest.main()

import base64
import http.client
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch

from private_beta_access import provision
from private_beta_launch import launch
from alpha_launch import CORPUS_ID

HOST="aha.example.invalid"


class PrivateBetaLaunchTests(unittest.TestCase):
    def setUp(self):
        td=TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root=Path(td.name)
        self.config=self.root/"access.json"
        self.credential=self.root/"credential"
        provision(HOST,self.config,self.credential)

    def test_requires_explicit_confirmation_before_loading(self):
        with patch("private_beta_launch.PrivateBetaAccess.load") as load:
            with self.assertRaises(ValueError):
                with launch(self.config,port=0):
                    self.fail("Unexpected launch")
            load.assert_not_called()

    def test_invalid_config_or_port_stops_before_server(self):
        with patch("private_beta_launch.make_server") as server:
            for port in (-1,65536,True):
                with self.assertRaises(ValueError):
                    with launch(self.config,port,confirm_private_proxy=True):
                        self.fail("Unexpected launch")
            self.config.chmod(0o644)
            with self.assertRaises(ValueError):
                with launch(self.config,0,confirm_private_proxy=True):
                    self.fail("Unexpected launch")
            server.assert_not_called()

    def test_launch_pinned_demo_with_real_local_provisioning(self):
        user,password=self.credential.read_text().splitlines()
        auth="Basic "+base64.b64encode((user+":"+password).encode()).decode()
        with launch(self.config,0,confirm_private_proxy=True) as server:
            self.assertEqual(server.server_address[0],"127.0.0.1")
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                def request(headers):
                    c=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
                    try:
                        c.request("GET","/api/info",headers=headers)
                        r=c.getresponse()
                        return r.status,json.loads(r.read())
                    finally:
                        c.close()
                self.assertEqual(request({"Host":HOST})[0],401)
                status,info=request({"Host":HOST,"Authorization":auth})
                self.assertEqual(status,200)
                self.assertEqual(info["corpus_id"],CORPUS_ID)
                self.assertEqual(info["access_mode"],"private_beta")
                for k in ("draft_available","reading_demo_available","insight_demo_available"):
                    self.assertFalse(info[k])
            finally:
                server.shutdown()
                thread.join()

    def test_temporary_corpus_is_removed_on_exit(self):
        from private_beta_launch import prepare_demo
        seen=[]
        def capture(work):
            root=prepare_demo(work)
            seen.append(root)
            return root
        with patch("private_beta_launch.prepare_demo",side_effect=capture):
            with launch(self.config,0,confirm_private_proxy=True):
                self.assertTrue(seen[0].exists())
            self.assertFalse(seen[0].exists())


if __name__=="__main__":
    unittest.main()

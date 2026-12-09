import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from contextlib import contextmanager
from alpha_launch import prepare_demo,launch,CORPUS_ID

class AlphaLaunchTests(unittest.TestCase):
    def test_pinned_demo_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=prepare_demo(tmp)
            self.assertEqual((root/"manifest.sha256").read_text().strip(),CORPUS_ID)
            with self.assertRaises(ValueError):
                prepare_demo(tmp)

    def test_rule_only_default_and_temp_cleanup(self):
        with tempfile.TemporaryDirectory() as upstream:
            roots=[]
            @contextmanager
            def fake_server(root,cid,**kwargs):
                roots.append(root)
                self.assertTrue(root.exists())
                self.assertEqual(cid,CORPUS_ID)
                self.assertTrue(kwargs["allow_demo"])
                self.assertTrue(kwargs["reading_demo"])
                self.assertEqual(kwargs["insight_demo_root"],Path(upstream).resolve())
                self.assertIsNone(kwargs["predict"])
                self.assertIsNone(kwargs["budget"])
                yield "local-server"
            with patch("alpha_launch.make_server",side_effect=fake_server), \
                 patch("alpha_launch.prepare_model",side_effect=AssertionError("Training not opted in")):
                with launch(upstream,port=0) as server:
                    self.assertEqual(server,"local-server")
                    self.assertTrue(roots[0].exists())
                self.assertFalse(roots[0].exists())

    def test_bad_launch_options(self):
        with tempfile.TemporaryDirectory() as tmp:
            for port,model in ((-1,False),(65536,False),(8765,"yes")):
                with self.assertRaises(ValueError):
                    with launch(tmp,port,model):
                        self.fail("Invalid options reached server")

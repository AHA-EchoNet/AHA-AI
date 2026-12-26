import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from academy_memory_140 import operate
from academy_teacher_13 import VENUES


def start(v):
    return f"Vurder tekst: Hvorfor stengte {v}? Liv tror at {v} stengte fordi strømmen gikk."


class Memory(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "local.sqlite"

    def test_restart(self):
        rev = "new"
        for cmd, expected in [(start("hallen"), "hypotese"),
                              ("Ny opplysning: Rapporten oppgir at hallen stengte på grunn av strømbruddet.", "dokumenthenvisning"),
                              ("Ny opplysning: Stengingen av hallen skyldtes ikke strømbruddet.", "konflikt")]:
            script = Path(__file__).with_name("academy_memory_140.py")
            env = dict(os.environ, PYTHONPATH=str(script.resolve().parents[2]/"knowledge"))
            r = json.loads(subprocess.check_output([sys.executable, str(script), str(self.path), "save", rev],
                           input=cmd, text=True, env=env))
            rev = r["revision"]
            self.assertEqual(r["active"]["status"], expected)
            self.assertFalse(r["truth_verified"] or r["canonical_write"])

    def test_cases(self):
        rev = "new"
        for v in VENUES:
            rev = operate(self.path, "save", rev, start(v))["revision"]
        for v in VENUES:
            r = operate(self.path, "save", rev, "Bytt sak: "+v)
            self.assertEqual(r["active"]["venue"], v)
            rev = r["revision"]
        self.assertEqual(r["cases"].count("hypotese"), 6)
        r = operate(self.path, "save", rev, "Avslutt årsakssak")
        self.assertEqual(r["cases"].count("hypotese"), 5)

    def test_stale_and_erase(self):
        rev = operate(self.path, "save", "new", start("hallen"))["revision"]
        for action, token, cmd in [("erase","new",None), ("save","new",start("parken")),
                                   ("save",rev,start("hallen")), ("save",rev,"Nytt tema")]:
            with self.assertRaises(ValueError):
                operate(self.path, action, token, cmd)
        self.assertEqual(operate(self.path,"show")["revision"], rev)
        operate(self.path,"erase",rev)
        self.assertIsNone(operate(self.path,"show")["active"])

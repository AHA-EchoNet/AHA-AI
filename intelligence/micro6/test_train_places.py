import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from train_places import prepare, compare, digest


class Gate(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        folder = self.root/"data/places"
        folder.mkdir(parents=True)
        self.a, self.p = {}, {}
        for key, split in zip("ab", ("train","test")):
            raw = json.dumps(dict(id=key, desc="Sted "+key)).encode()
            (folder/(key+".json")).write_bytes(raw)
            pair = dict(field="desc", index=0, yes=key+" her?", no=key+" der?")
            self.p[key] = pair
            self.a[key] = dict(editorial=True, sources=True, rights=True, privacy=True,
                               overlap=True, reviewer="fixture", split=split, sha256=digest(raw),
                               pair_sha256=digest(json.dumps(pair, sort_keys=True).encode()))
        (folder/"manifest.json").write_text('{"files":["places/a.json","places/b.json"]}')
        def git(*args):
            return subprocess.check_output(["git",*args],cwd=self.root)
        git("init","-q")
        git("add","data")
        git("-c","user.email=t@example.org","-c","user.name=test","commit","-qm","fixture")
        self.rev = git("rev-parse","HEAD").decode().strip()

    def build(self):
        return prepare(self.root,self.rev,self.a,self.p)

    def test_split(self):
        banks, report = self.build()
        updates = []
        result = compare(banks,lambda t: 0,updates.extend)
        self.assertEqual(updates,[("Sted a a her?",0),("Sted a a der?",1)])
        self.assertEqual(result["before"],dict(total=2,correct=1,pairs=0))
        self.assertEqual(result["before"],result["after"])
        self.assertNotIn("Sted",json.dumps(report))

    def test_flags(self):
        for flag in ("editorial","sources","rights","privacy","overlap"):
            self.a["b"][flag] = False
            self.assertRaises(ValueError,self.build)
            self.a["b"][flag] = True

    def test_changed_pair(self):
        self.p["a"]["yes"] = "Endret?"
        self.assertRaises(ValueError,self.build)

    def test_changed_source(self):
        (self.root/"data/places/a.json").write_text('{"id":"a","desc":"Ny"}')
        self.assertRaises(ValueError,self.build)

    def test_missing_holdout(self):
        self.a["b"]["split"] = "train"
        self.assertRaises(ValueError,self.build)

    def test_duplicate_question(self):
        self.p["b"]["yes"] = "A her?"
        self.a["b"]["pair_sha256"] = digest(json.dumps(self.p["b"],sort_keys=True).encode())
        self.assertRaises(ValueError,self.build)

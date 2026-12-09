import json
import unittest
from pathlib import Path
from source_inventory import count_tree

REV="a"*40
REPO="Paradispartiet/History-Go"


class InventoryTests(unittest.TestCase):
    def tree(self):
        return {"sha":"b"*40,"truncated":False,"tree":[
            {"type":"blob","path":"data/places/a.json","size":100},
            {"type":"blob","path":"data/places/b.json","size":200},
            {"type":"blob","path":"data/quiz/manifest.json","size":20},
            {"type":"blob","path":"data/quiz/image.png","size":10},
            {"type":"tree","path":"data/places"}]}

    def test_metadata_counts(self):
        r=count_tree(self.tree(),REPO,REV)
        self.assertEqual(r["groups"],{"places":{"files":2,"bytes":300},"quiz":{"files":1,"bytes":20}})

    def test_truncated(self):
        d=self.tree();d["truncated"]=True
        with self.assertRaisesRegex(ValueError,"Incomplete"):
            count_tree(d,REPO,REV)

    def test_duplicate(self):
        d=self.tree();d["tree"].append(d["tree"][0])
        with self.assertRaises(ValueError):
            count_tree(d,REPO,REV)

    def test_pinned_revision(self):
        with self.assertRaises(ValueError):
            count_tree(self.tree(),REPO,"main")

    def test_snapshot_counts(self):
        snapshot=json.loads((Path(__file__).parent/"inventory-2026-12-08.json").read_text())
        hg,aha,academy=snapshot["sources"]
        self.assertEqual(sum(g["files"] for g in hg["groups"].values()),5013)
        self.assertEqual(sum(g["bytes"] for g in hg["groups"].values()),91219772)
        self.assertEqual(sum(g["files"] for g in academy["groups"].values()),43)
        self.assertEqual(aha["registers"]["sprakbibliotek"]["entries"],1170)
        self.assertEqual(aha["registers"]["klisjebibliotek"]["draft"],1005)
        self.assertEqual(snapshot["production_records_imported"],0)

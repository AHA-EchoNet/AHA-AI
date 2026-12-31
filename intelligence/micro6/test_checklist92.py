import json
import unittest
import test_train_places
from checklist92 import checklist


class Checklist(unittest.TestCase):
    setUp = test_train_places.Gate.setUp

    def report(self):
        return checklist(self.root,dict(revision=self.rev,pairs=self.p,approvals=self.a))

    def test_valid(self):
        report = self.report()
        self.assertEqual(report["status"],"ready")
        self.assertNotIn("Sted",json.dumps(report))
        self.assertEqual(report["splits"],{"train":1,"test":1})

    def test_stale_while_pending(self):
        self.a["a"]["editorial"] = False
        self.p["b"]["yes"] = "Har spørsmålet endret seg?"
        report = self.report()
        self.assertEqual(report["items"][1]["pending"],["changed_pair"])
        self.assertEqual(report["status"],"blocked")

    def test_source_while_pending(self):
        self.a["a"]["reviewer"] = ""
        (self.root/"data/places/b.json").write_text('{"id":"b","desc":"Annet"}')
        self.assertIn("changed_source",self.report()["items"][1]["pending"])

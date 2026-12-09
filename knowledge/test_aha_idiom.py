import hashlib
import json
import unittest

from source_review import prepare, approved_export
from aha_idiom import PATH

REPO="EchoNetAHA/AHA-EchoNet"
REV="a"*40


def fixture(status="kildekontrollert",supports="meaning, usage"):
    return {"schema_version":1,"language":"nb","entries":[{
        "id":"kl-00001","expression":"Et testuttrykk","meaning":"En illustrativ betydning.",
        "critical_analysis":"Analyse skal ikke importeres",
        "cultural_hypothesis":"Hypotese skal ikke importeres",
        "assessment":"misvisende","alternative":"Alternativ skal ikke importeres",
        "status":status,"sources":[{"url":"https://example.org/meaning",
                                    "verification":"verified","supports":supports}]}]}


def queue(doc):
    raw=json.dumps(doc).encode()
    return raw,prepare(raw,"idiom",REPO,REV,PATH)


def approve(review):
    review["entries"]["kl-00001"].update(training_approved=True,
        redistribution_approved=True,public_content=True,meaning_reviewed=True,
        reviewer="Test reviewer",rights="Synthetic fixture",
        group_id="test-group",canonical_fact_ids=["test-meaning"])


class IdiomTests(unittest.TestCase):
    def test_pending_and_meaning_only(self):
        raw,review=queue(fixture())
        self.assertFalse(review["entries"]["kl-00001"]["meaning_reviewed"])
        with self.assertRaises(ValueError):
            approved_export(raw,review)
        approve(review)
        row,=approved_export(raw,review)
        self.assertEqual(row["content"]["definition"],"En illustrativ betydning.")
        self.assertNotIn("skal ikke importeres",json.dumps(row))
        self.assertEqual(row["origin"]["verified_source_urls"],["https://example.org/meaning"])

    def test_draft_cannot_be_approved_by_queue(self):
        raw,review=queue(fixture("utkast"))
        approve(review)
        with self.assertRaisesRegex(ValueError,"editorial review"):
            approved_export(raw,review)

    def test_usage_is_not_meaning(self):
        raw,review=queue(fixture(supports="usage, origin"))
        self.assertEqual(review["entries"],{})
        self.assertEqual(review["excluded_candidates"],1)

    def test_meaning_review_required(self):
        raw,review=queue(fixture())
        approve(review)
        review["entries"]["kl-00001"]["meaning_reviewed"]=False
        with self.assertRaises(ValueError):
            approved_export(raw,review)

    def test_stale_bytes(self):
        raw,review=queue(fixture())
        approve(review)
        with self.assertRaises(ValueError):
            approved_export(raw+b" ",review)

    def test_duplicate_id(self):
        doc=fixture()
        doc["entries"]*=2
        with self.assertRaises(ValueError):
            queue(doc)

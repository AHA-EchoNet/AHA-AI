import copy
from datetime import date
import json
import unittest

from knowledge import split_for
from pilot_decisions import prepare
from pilot_quality_audit import digest
from pilot_rights_registry import prepare_registry, validate_registry, check_accepted

TODAY = date(2026, 12, 12)
REVISIONS = {"speech": "a"*64, "literature": "b"*64, "municipal": "c"*64}
GROUP = next("fixture:" + str(i) for i in range(1000)
             if split_for("fixture:" + str(i)) == "train")


def item(n, source="literature", name="work-a.xml"):
    text = "Dette er en fiktiv tekstpassasje nummer %s." % n
    return dict(text=text, sha256=digest(text), source=source, group=GROUP,
                split="train", locator=str(n) if source=="speech" else [name,n],
                flags=[], language_hint="nb")


def grant(row):
    row.update(permissions=dict.fromkeys(row["permissions"], "granted"),
               basis="Synthetic permission fixture", reviewer="Fixture reviewer",
               evidence_url="https://example.invalid/permission",
               evidence_sha256="d"*64, reviewed_on="2026-12-01", valid_until="")


def accept(row):
    row.update(decision="accept", reviewer="Fixture reviewer",
               rights_basis="Synthetic permission fixture")
    row["checks"] = dict.fromkeys(row["checks"], True)


class RightsRegistryTests(unittest.TestCase):
    def setUp(self):
        self.items = [item(1), item(2), item(3, name="work-b.xml"),
                      item(4,"speech"), item(5,"speech"),
                      item(6,"municipal","document-a")]
        self.registry = prepare_registry(self.items, REVISIONS)

    def validate(self):
        return validate_registry(self.items, REVISIONS, self.registry, today=TODAY)

    def links(self, review):
        return check_accepted(self.items, REVISIONS, self.registry, review, today=TODAY)

    def scope(self, locator):
        return next(r for r in self.registry["scopes"] if r["scope_locator"] == locator)

    def test_scope_separation_and_pending(self):
        summary, links = self.validate()
        self.assertEqual(summary["scopes"], 4)
        self.assertEqual(summary["scope_status"], {"pending":4})
        self.assertEqual(summary["passage_status"], {"pending":6})
        self.assertEqual(len(links), 6)
        self.assertFalse(summary["rights_verified"])

    def test_deterministic_inventory(self):
        self.assertEqual(self.registry, prepare_registry(reversed(self.items),REVISIONS))

    def test_same_author_not_same_work(self):
        grant(self.scope("work-a.xml"))
        _, links = self.validate()
        self.assertEqual(links[self.items[0]["sha256"]]["status"],"recorded_all_permissions")
        self.assertEqual(links[self.items[1]["sha256"]]["status"],"recorded_all_permissions")
        self.assertEqual(links[self.items[2]["sha256"]]["status"],"pending")

    def test_archive_revision_change(self):
        with self.assertRaises(ValueError):
            validate_registry(self.items,dict(REVISIONS,literature="e"*64),self.registry,today=TODAY)

    def test_metadata_change(self):
        rows = copy.deepcopy(self.items)
        rows[0]["language_hint"] = "nn"
        with self.assertRaises(ValueError):
            validate_registry(rows,REVISIONS,self.registry,today=TODAY)

    def test_membership_tampering(self):
        self.scope("work-a.xml")["passage_sha256"].append(self.items[2]["sha256"])
        with self.assertRaises(ValueError):
            self.validate()

    def test_duplicate_or_missing_scope(self):
        self.registry["scopes"][-1] = self.registry["scopes"][0]
        with self.assertRaises(ValueError):
            self.validate()

    def test_invalid_inventory(self):
        with self.assertRaises(ValueError):
            prepare_registry(self.items+[self.items[0]],REVISIONS)
        with self.assertRaises(ValueError):
            prepare_registry([dict(self.items[0],text="changed")],REVISIONS)
        with self.assertRaises(ValueError):
            prepare_registry([dict(self.items[0],locator="bad")],REVISIONS)

    def test_grant_requires_evidence(self):
        row=self.scope("work-a.xml")
        grant(row)
        row["evidence_sha256"]=""
        with self.assertRaises(ValueError):
            self.validate()

    def test_unsafe_url(self):
        row=self.scope("work-a.xml")
        grant(row)
        row["evidence_url"]="https://user:secret@example.invalid"
        with self.assertRaises(ValueError):
            self.validate()

    def test_future_review(self):
        row=self.scope("work-a.xml")
        grant(row)
        row["reviewed_on"]="2027-01-01"
        with self.assertRaises(ValueError):
            self.validate()

    def test_expiration(self):
        row=self.scope("work-a.xml")
        grant(row)
        row["valid_until"]="2026-12-11"
        summary,_=self.validate()
        self.assertEqual(summary["passage_status"]["expired"],2)

    def test_partial_and_denied(self):
        row=self.scope("work-a.xml")
        grant(row)
        row["permissions"]["redistribution"]="pending"
        self.assertEqual(self.validate()[0]["scope_status"]["partial"],1)
        row["permissions"]["redistribution"]="denied"
        self.assertEqual(self.validate()[0]["scope_status"]["denied"],1)

    def test_pending_individual_acceptance_blocked(self):
        review=prepare(self.items)
        accept(review[0])
        with self.assertRaises(ValueError):
            self.links(review)

    def test_rights_basis_must_match(self):
        grant(self.scope("work-a.xml"))
        review=prepare(self.items)
        accept(review[0])
        review[0]["rights_basis"]="Different evidence"
        with self.assertRaises(ValueError):
            self.links(review)

    def test_links_do_not_approve_unsampled_members(self):
        grant(self.scope("work-a.xml"))
        review=prepare(self.items)
        accept(review[0])
        before=copy.deepcopy(review)
        result=self.links(review)
        self.assertEqual(len(result["accepted_links"]),1)
        self.assertEqual(result["accepted_links"][0]["sha256"],self.items[0]["sha256"])
        self.assertEqual(review,before)
        self.assertEqual(result["summary"]["training_approved"],0)
        self.assertFalse(result["corpus_created"])
        self.assertNotIn("Fixture reviewer",json.dumps(result))
        self.assertNotIn("work-a.xml",json.dumps(result))

    def test_empty_inventory(self):
        registry=prepare_registry([],REVISIONS)
        summary,links=validate_registry([],REVISIONS,registry,today=TODAY)
        self.assertEqual(summary["population"],0)
        self.assertEqual(links,{})

    def test_registered_export(self):
        from pilot_export import export_registered
        review=prepare(self.items)
        accept(review[0])
        with self.assertRaises(ValueError):
            export_registered(self.items,REVISIONS,self.registry,review,
                              confirm_public_content=True,today=TODAY)
        grant(self.scope("work-a.xml"))
        with self.assertRaises(ValueError):
            export_registered(self.items,REVISIONS,self.registry,review,today=TODAY)
        rows=export_registered(self.items,REVISIONS,self.registry,review,
                               confirm_public_content=True,today=TODAY).splitlines()
        self.assertEqual(len(rows),1)
        self.assertEqual(json.loads(rows[0])["content"]["text"],self.items[0]["text"])
        self.assertEqual(review[1]["decision"],"pending")

    def test_expired_scope_blocks_registered_export(self):
        from pilot_export import export_registered
        row=self.scope("work-a.xml")
        grant(row)
        row["valid_until"]="2026-12-11"
        review=prepare(self.items)
        accept(review[0])
        with self.assertRaises(ValueError):
            export_registered(self.items,REVISIONS,self.registry,review,
                              confirm_public_content=True,today=TODAY)

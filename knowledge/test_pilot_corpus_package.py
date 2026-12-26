import copy
from datetime import date
import json
from pathlib import Path
import tempfile
import unittest

from knowledge import split_for
from pilot_decisions import prepare
from pilot_quality_audit import digest
from pilot_rights_registry import prepare_registry
from pilot_corpus_package import build_package, write_package, verify_package
from test_pilot_rights_registry import REVISIONS, grant, accept, item, TODAY

VALIDATION_GROUP = next("validation-fixture:" + str(i) for i in range(1000)
                        if split_for("validation-fixture:" + str(i)) == "validation")


class PilotPackageTests(unittest.TestCase):
    def setUp(self):
        self.items = [item(1), item(2, name="work-b.xml"), item(3, name="work-c.xml")]
        self.items[1].update(group=VALIDATION_GROUP, split="validation")
        self.registry = prepare_registry(self.items, REVISIONS)
        for scope in self.registry["scopes"]:
            grant(scope)
        self.review = prepare(self.items)
        accept(self.review[0])
        accept(self.review[1])

    def build(self):
        return build_package(self.items, REVISIONS, self.registry, self.review,
                             confirm_public_content=True, today=TODAY)

    def test_only_reviewed_split_records(self):
        manifest, files = self.build()
        self.assertEqual(manifest["accepted"], 2)
        self.assertEqual(manifest["splits"]["train"]["records"], 1)
        self.assertEqual(manifest["splits"]["validation"]["records"], 1)
        self.assertFalse(manifest["production_ready"])
        self.assertFalse(manifest["held_out_test_available"])
        self.assertFalse(manifest["training_started"])
        self.assertEqual(self.review[2]["decision"], "pending")
        self.assertNotIn("test.jsonl", files)

    def test_trainer_excludes_review_metadata(self):
        _, files = self.build()
        row = json.loads(files["train.jsonl"])
        self.assertEqual(row["text"], self.items[0]["text"])
        self.assertNotIn("source", row)
        self.assertNotIn("reviewer", row)
        self.assertNotIn("rights", row)
        evidence = json.loads(files["evidence.json"])
        self.assertEqual(len(evidence), 2)
        self.assertTrue(all(len(r["individual_decision_sha256"]) == 64 for r in evidence))

    def test_missing_confirmation(self):
        with self.assertRaises(ValueError):
            build_package(self.items, REVISIONS, self.registry, self.review, today=TODAY)

    def test_both_splits_required(self):
        self.review[1]["decision"] = "pending"
        with self.assertRaises(ValueError):
            self.build()

    def test_pending_permission_blocked(self):
        self.registry = prepare_registry(self.items, REVISIONS)
        with self.assertRaises(ValueError):
            self.build()

    def test_red_risk_blocked(self):
        text = "Jeg heter Testperson og går til byen i dag."
        self.items[0].update(text=text, sha256=digest(text))
        self.registry = prepare_registry(self.items, REVISIONS)
        for scope in self.registry["scopes"]:
            grant(scope)
        self.review = prepare(self.items)
        accept(self.review[0])
        accept(self.review[1])
        self.review[0]["reason"] = "Synthetic review"
        with self.assertRaisesRegex(ValueError, "Red risk"):
            self.build()

    def test_yellow_requires_reason(self):
        text = "Dette er en mulig avbrutt setning uten punktum"
        self.items[0].update(text=text, sha256=digest(text))
        self.registry = prepare_registry(self.items, REVISIONS)
        for scope in self.registry["scopes"]:
            grant(scope)
        self.review = prepare(self.items)
        accept(self.review[0])
        accept(self.review[1])
        with self.assertRaisesRegex(ValueError, "Reason required"):
            self.build()
        self.review[0]["reason"] = "Synthetic fragment review"
        self.assertEqual(self.build()[0]["accepted"], 2)

    def test_deterministic_order(self):
        first = self.build()
        self.items.reverse()
        self.review.reverse()
        self.assertEqual(first, self.build())

    def test_private_permissions_and_verify(self):
        manifest, files = self.build()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "private"
            write_package(root, files)
            self.assertEqual(root.stat().st_mode & 0o777, 0o700)
            self.assertTrue(all(p.stat().st_mode & 0o777 == 0o600 for p in root.iterdir()))
            self.assertEqual(verify_package(root, self.items, REVISIONS, self.registry,
                                            self.review, today=TODAY), manifest)
            with self.assertRaises((ValueError, FileExistsError)):
                write_package(root, files)

    def test_tampering_even_with_rehashed_manifest(self):
        manifest, files = self.build()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "private"
            write_package(root, files)
            changed = files["train.jsonl"].replace("fiktiv", "endret")
            (root / "train.jsonl").write_text(changed, encoding="utf-8")
            manifest["files"]["train.jsonl"] = {"sha256":digest(changed),
                                                "bytes":len(changed.encode())}
            new_manifest = json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2)+"\n"
            (root / "manifest.json").write_text(new_manifest, encoding="utf-8")
            (root / "manifest.sha256").write_text(digest(new_manifest)+"\n")
            with self.assertRaises(ValueError):
                verify_package(root, self.items, REVISIONS, self.registry, self.review, today=TODAY)

    def test_expiry_after_freeze(self):
        for scope in self.registry["scopes"]:
            scope["valid_until"] = TODAY.isoformat()
        _, files = self.build()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "private"
            write_package(root, files)
            with self.assertRaises(ValueError):
                verify_package(root, self.items, REVISIONS, self.registry, self.review,
                               today=date(2026,12,13))

    def test_changed_review_rejected(self):
        _, files = self.build()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "private"
            write_package(root, files)
            changed = copy.deepcopy(self.review)
            changed[0]["reviewer"] = "Another fixture reviewer"
            with self.assertRaises(ValueError):
                verify_package(root, self.items, REVISIONS, self.registry, changed, today=TODAY)

    def test_worktree_rejected(self):
        _, files = self.build()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".git").mkdir()
            with self.assertRaises(ValueError):
                write_package(root / "private", files)

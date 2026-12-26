import copy
import json
import unittest
from academy_writing_intake import stage


def fixture():
    candidate = dict(schema="aha.skrivetrening.candidate.v1", genre="Feature",
                     methods=["M01", "M02", "M14", "M15"],
                     before="Syntetisk original.", after="Syntetisk forbedring.",
                     feedback="Presiser formuleringen.", origin="synthetic",
                     attestations=dict.fromkeys(("rights", "privacy", "review"), "self_attested"),
                     status="candidate_requires_independent_review",
                     trainingAuthorized=False, exportScope="manual_local_only")
    record = dict(schema="aha.skrivetrening.record.v1", candidate=candidate,
                  category="precision", lesson="Vær konkret.",
                  status="candidate_requires_independent_review", trainingAuthorized=False)
    return dict(schema="aha.skrivetrening.library.v1", records=[record],
                trainingAuthorized=False, storage="session_only")


def raw(data):
    return json.dumps(data, ensure_ascii=False).encode()


class WritingIntakeTests(unittest.TestCase):
    def test_metadata_only(self):
        result = stage(raw(fixture()))
        self.assertEqual(result["candidate_count"], 1)
        self.assertEqual(result["training_approved"], 0)
        self.assertFalse(result["training_started"])
        self.assertFalse(result["canonical_write"])
        serialized = json.dumps(result, ensure_ascii=False)
        for value in ("Syntetisk original.", "Syntetisk forbedring.", "Vær konkret.",
                      "Presiser formuleringen."):
            self.assertNotIn(value, serialized)
        self.assertEqual(result["candidates"][0]["split"], "unassigned")
        self.assertEqual(set(result["candidates"][0]["permissions"].values()), {"pending"})

    def test_exact_input_bound(self):
        data = fixture()
        first = stage(raw(data))
        data["records"][0]["lesson"] = "Annet prinsipp."
        second = stage(raw(data))
        self.assertNotEqual(first["source_sha256"], second["source_sha256"])
        self.assertNotEqual(first["candidates"][0]["candidate_sha256"],
                            second["candidates"][0]["candidate_sha256"])
        self.assertEqual(first["candidates"][0]["revision_pair_sha256"],
                         second["candidates"][0]["revision_pair_sha256"])

    def test_no_training_authorization(self):
        for level in ("library", "record", "candidate"):
            data = fixture()
            targets = dict(library=data, record=data["records"][0],
                           candidate=data["records"][0]["candidate"])
            targets[level]["trainingAuthorized"] = True
            with self.assertRaises(ValueError):
                stage(raw(data))

    def test_duplicate_pair(self):
        data = fixture()
        second = copy.deepcopy(data["records"][0])
        second["category"] = "genre"
        data["records"].append(second)
        with self.assertRaises(ValueError):
            stage(raw(data))

    def test_bad_attestation(self):
        data = fixture()
        data["records"][0]["candidate"]["attestations"]["privacy"] = "unknown"
        with self.assertRaises(ValueError):
            stage(raw(data))

    def test_missing_core_method(self):
        data = fixture()
        data["records"][0]["candidate"]["methods"].remove("M14")
        with self.assertRaises(ValueError):
            stage(raw(data))

    def test_bad_category_and_origin(self):
        for field, value in (("category", "unknown"), ("lesson", "")):
            data = fixture()
            data["records"][0][field] = value
            with self.assertRaises(ValueError):
                stage(raw(data))
        data = fixture()
        data["records"][0]["candidate"]["origin"] = "unknown"
        with self.assertRaises(ValueError):
            stage(raw(data))

    def test_reject_extra_fields_and_empty_library(self):
        data = fixture()
        data["records"][0]["secret"] = "not expected"
        with self.assertRaises(ValueError):
            stage(raw(data))
        data = fixture()
        data["records"] = []
        with self.assertRaises(ValueError):
            stage(raw(data))

    def test_identical_text_and_size_limit(self):
        data = fixture()
        c = data["records"][0]["candidate"]
        c["after"] = c["before"]
        with self.assertRaises(ValueError):
            stage(raw(data))
        with self.assertRaises(ValueError):
            stage(b"x" * 16_000_001)

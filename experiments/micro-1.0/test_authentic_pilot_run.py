import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from authentic_pilot_run import run
from private_pilot_run import synthetic_files, _run_verified
from pilot_training_plan import config, plan_from_verified_files


class AuthenticPilotRunnerTests(unittest.TestCase):
    def setUp(self):
        self.settings = config(preset="small", steps=2, batch=2, vocab=280, interval=1)

    def test_missing_confirmation_never_loads_archives(self):
        with tempfile.TemporaryDirectory() as td, patch("authentic_pilot_run.from_archives") as load:
            root = Path(td)
            with self.assertRaisesRegex(ValueError, "Explicit private training"):
                run(*([root / "missing"] * 6), root / "run", self.settings)
            load.assert_not_called()
            self.assertFalse((root / "run").exists())

    def test_failed_evidence_never_starts_engine(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            with patch("authentic_pilot_run.from_archives", side_effect=ValueError("Missing approvals")), patch("authentic_pilot_run._run_verified") as engine:
                with self.assertRaisesRegex(ValueError, "Missing approvals"):
                    run(*([root / "missing"] * 6), root / "run", self.settings,
                        confirm_private_training=True)
                engine.assert_not_called()
            self.assertFalse((root / "run").exists())

    def test_shared_engine_handoff_binding_on_synthetic_fixture_only(self):
        manifest, files = synthetic_files()
        plan, tok = plan_from_verified_files(manifest, files, self.settings)
        inputs = {k: files[k] for k in ("train.jsonl", "validation.jsonl")}
        binding = {"fixture": "synthetic test only", "production_ready": False}
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            first = _run_verified(root / "first", self.settings, plan, tok, inputs,
                                  handoff=binding, stop_after=1)
            self.assertEqual(first["mode"], "authentic-private-pilot")
            self.assertFalse(first["production_ready"])
            self.assertEqual(json.loads((root / "first" / "handoff.json").read_text()), binding)
            with self.assertRaisesRegex(ValueError, "configuration mismatch"):
                _run_verified(root / "changed", self.settings, plan, tok, inputs,
                              handoff={"fixture": "different evidence"},
                              resume=root / "first" / first["checkpoint"],
                              resume_sha=first["checkpoint_sha256"])
            self.assertFalse((root / "changed").exists())
            resumed = _run_verified(root / "resumed", self.settings, plan, tok, inputs,
                                    handoff=binding, resume=root / "first" / first["checkpoint"],
                                    resume_sha=first["checkpoint_sha256"])
            self.assertEqual(resumed["completed_steps"], 2)
            self.assertEqual(resumed["resumed_from"], 1)
            self.assertFalse(resumed["production_ready"])

    def test_changed_dataset_rejected_before_output(self):
        manifest, files = synthetic_files()
        plan, tok = plan_from_verified_files(manifest, files, self.settings)
        files["train.jsonl"] += "changed"
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "run"
            with self.assertRaisesRegex(ValueError, "Dataset binding"):
                _run_verified(out, self.settings, plan, tok, files)
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()

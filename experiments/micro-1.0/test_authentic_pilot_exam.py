import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from authentic_pilot_exam import exam, run, verified_models
from private_pilot_run import synthetic_files, _run_verified, json_bytes
from pilot_training_plan import config, plan_from_verified_files


class AuthenticPilotExamTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name) / "completed"
        settings = config(preset="small", steps=3, batch=2, vocab=280, interval=2)
        manifest, files = synthetic_files()
        plan, tokenizer = plan_from_verified_files(manifest, files, settings)
        inputs = {k:files[k] for k in ("train.jsonl", "validation.jsonl")}
        binding = dict(fixture="synthetic only", evaluation_records=3, production_ready=False)
        cls.handoff = plan, tokenizer, inputs, binding
        cls.report = _run_verified(cls.root, settings, plan, tokenizer, inputs, handoff=binding)
        cls.rows = [dict(id="exam"+str(i), source="literature" if i<2 else "municipal",
                         group="fixture"+str(i), text="Fiktiv eksamenssetning med ukjente ord "+str(i)+".")
                    for i in range(3)]

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_final_paired_scores_and_source_accounting(self):
        result = exam(self.root, self.report["checkpoint_sha256"], self.handoff, self.rows)
        self.assertEqual(result["overall"]["records"], 3)
        self.assertEqual(result["by_source"]["literature"]["records"], 2)
        self.assertEqual(result["by_source"]["municipal"]["records"], 1)
        self.assertEqual(sum(r["tokens"] for r in result["by_source"].values()), result["overall"]["tokens"])
        self.assertEqual(result["selected_validation_step"], self.report["best_validation_step"])
        self.assertTrue(result["execution_completed"])
        self.assertFalse(result["production_ready"])
        self.assertFalse(result["general_language_understanding_verified"])
        for row in self.rows:
            self.assertNotIn(row["text"], json.dumps(result))
            self.assertNotIn(row["id"], json.dumps(result))

    def test_identical_scores_for_same_weights(self):
        from authentic_pilot_exam import score
        from pilot_holdout import paired_losses
        baseline, _, tok, _ = verified_models(self.root, self.report["checkpoint_sha256"], self.handoff)
        rows = score(baseline, self.rows, tok, 64, 2)
        result = paired_losses([r["id"] for r in self.rows], rows, rows)
        self.assertEqual(result["delta_nll"], 0)
        self.assertFalse(result["improved"])

    def test_changed_evidence_and_checkpoint_digest_rejected(self):
        with self.assertRaises(ValueError):
            exam(self.root, "0"*64, self.handoff, self.rows)
        changed = copy.deepcopy(self.handoff)
        changed[3]["fixture"] = "changed"
        with self.assertRaisesRegex(ValueError, "Run evidence mismatch"):
            exam(self.root, self.report["checkpoint_sha256"], changed, self.rows)

    def test_duplicate_or_missing_exam_rows_rejected(self):
        for rows in (self.rows[:-1], self.rows[:-1] + self.rows[:1]):
            with self.assertRaisesRegex(ValueError, "Evaluation inventory mismatch"):
                exam(self.root, self.report["checkpoint_sha256"], self.handoff, rows)

    def test_no_exam_for_paused_run(self):
        plan, tok, inputs, binding = self.handoff
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "paused"
            paused = _run_verified(root, plan["configuration"], plan, tok, inputs,
                                   handoff=binding, stop_after=1)
            with self.assertRaisesRegex(ValueError, "Completed pinned"):
                exam(root, paused["checkpoint_sha256"], self.handoff, self.rows)

    def test_confirmation_and_existing_output_guard(self):
        with tempfile.TemporaryDirectory() as td, patch("authentic_pilot_exam.evaluation_from_archives") as load:
            root = Path(td)
            with self.assertRaisesRegex(ValueError, "Explicit final"):
                run(*([root/"missing"]*7), root/"exam.json", checkpoint_sha="0"*64)
            (root/"exam.json").write_text("existing")
            with self.assertRaises(FileExistsError):
                run(*([root/"missing"]*7), root/"exam.json", checkpoint_sha="0"*64, confirm_final_exam=True)
            load.assert_not_called()
            self.assertEqual((root/"exam.json").read_text(), "existing")


if __name__ == "__main__":
    unittest.main()

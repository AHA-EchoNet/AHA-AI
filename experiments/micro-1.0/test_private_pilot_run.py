import json
from pathlib import Path
import tempfile
import unittest

import torch

from private_pilot_run import run
from pilot_training_plan import config


class PrivatePilotRunTests(unittest.TestCase):
    def settings(self):
        return config(preset="small",steps=4,batch=2,vocab=280,interval=2)

    def test_resume_identical_to_continuous_training(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            full=run(root/"full",self.settings())
            first=run(root/"first",self.settings(),stop_after=1)
            self.assertEqual(first["status"],"paused")
            self.assertEqual([r["step"] for r in first["history"]],[0])
            resumed=run(root/"resumed",self.settings(),
                        resume=root/"first"/first["checkpoint"],resume_sha=first["checkpoint_sha256"])
            for key in ("history","training_losses","tokens_processed","best_validation_step","best_validation_loss"):
                self.assertEqual(full[key],resumed[key])
            a=torch.load(root/"full"/full["checkpoint"],weights_only=True)
            b=torch.load(root/"resumed"/resumed["checkpoint"],weights_only=True)
            for field in ("model","best_model"):
                for key in a[field]:
                    self.assertTrue(torch.equal(a[field][key],b[field][key]),key)
            self.assertEqual(resumed["resumed_from"],1)
            self.assertEqual(resumed["status"],"complete")
            self.assertFalse(resumed["authentic_training_started"])
            self.assertFalse(resumed["production_ready"])

    def test_digest_and_configuration_guards(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            first=run(root/"first",self.settings(),stop_after=1)
            path=root/"first"/first["checkpoint"]
            with self.assertRaisesRegex(ValueError,"digest"):
                run(root/"wrong",self.settings(),resume=path,resume_sha="0"*64)
            with self.assertRaisesRegex(ValueError,"configuration"):
                run(root/"wrong",config(preset="small",steps=5,batch=2,vocab=280,interval=2),
                    resume=path,resume_sha=first["checkpoint_sha256"])
            self.assertFalse((root/"wrong").exists())

    def test_private_outputs_and_completed_step(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            out=root/"run"
            report=run(out,self.settings())
            self.assertEqual(report["completed_steps"],4)
            self.assertEqual([r["step"] for r in report["history"]],[0,2,4])
            self.assertEqual(report["mode"],"synthetic-only")
            self.assertEqual(out.stat().st_mode&0o777,0o700)
            self.assertTrue(all(p.stat().st_mode&0o777==0o600 for p in out.iterdir()))
            self.assertEqual(json.loads((out/"report.json").read_text()),report)
            self.assertEqual((out/(report["checkpoint"]+".sha256")).read_text().strip(),
                             report["checkpoint_sha256"])
            with self.assertRaises((ValueError,FileExistsError)):
                run(out,self.settings())
            with self.assertRaises(ValueError):
                run(root/"again",self.settings(),resume=out/report["checkpoint"],
                    resume_sha=report["checkpoint_sha256"])

    def test_resume_requires_expected_digest(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                run(Path(td)/"run",self.settings(),resume=Path(td)/"missing")

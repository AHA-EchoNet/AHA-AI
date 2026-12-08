import tempfile
import unittest
import json
from pathlib import Path

from build_static_demo import build


class StaticDemoTests(unittest.TestCase):
    def test_demo_files_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"site"
            report=build(out)
            self.assertEqual(report["mode"],"demo")
            self.assertEqual({p.name for p in out.iterdir()},
                             {"index.html","style.css","app.js","search.js","data.js",".nojekyll"})
            raw=(out/"data.js").read_text()
            rows=json.loads(raw.removeprefix("globalThis.AHA_DEMO = ").strip().removesuffix(";"))["rows"]
            self.assertTrue(rows)
            self.assertEqual(len(rows),report["records"])
            self.assertTrue(all(r["kind"]!="quiz" and r["id"].startswith("demo-") for r in rows))
            self.assertNotIn("Tidevann",raw)
            with self.assertRaises(FileExistsError):
                build(out)

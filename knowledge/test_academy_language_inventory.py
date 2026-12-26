"""Integration checks against the actual synthetic curriculum sources."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import academy_language_inventory as subject


class InventoryTests(unittest.TestCase):
    def test_actual_counts_and_metadata_only(self):
        result = subject.inventory()
        self.assertEqual(result["total"], 704)
        self.assertEqual(result["families"], dict(grammar=336, sentence=64,
                         meaning=68, contrast=16, contextual=132, writing=88))
        self.assertEqual(result["splits"], dict(train=336, validation=124, test=136,
                         examined_holdout=16, fresh_development=8, unassigned=84))
        self.assertEqual(result["training_authorized"], 0)
        self.assertFalse(result["independent_evaluation"])
        self.assertFalse(result["source_text_exported"])
        for row in result["records"]:
            self.assertEqual(set(row), {"id", "family", "group", "split", "training_authorized"})
            self.assertIs(row["training_authorized"], False)

    def test_duplicate_identity_rejected(self):
        def repeated(split):
            return [dict(word=split, tasks=[dict(id="duplicate")])]
        with self.assertRaisesRegex(ValueError, "Duplicate exercise"):
            subject.inventory(repeated)

    def test_group_crossing_splits_rejected(self):
        def crossed(split):
            return [dict(word="shared", tasks=[dict(id="crossing:" + split)])]
        with self.assertRaisesRegex(ValueError, "Group crosses splits"):
            subject.inventory(crossed)

    def test_cli_outside_repository(self):
        script = Path(subject.__file__).resolve()
        with tempfile.TemporaryDirectory() as cwd:
            for flags in ([], ["--summary"]):
                result = subprocess.run([sys.executable, str(script), *flags], cwd=cwd,
                                        check=True, capture_output=True, text=True)
                report = json.loads(result.stdout)
                self.assertEqual(report["total"], 704)
                self.assertEqual("records" in report, not bool(flags))

    def test_source_failures_are_not_hidden(self):
        with patch.object(subject, "assemble", side_effect=ValueError("Source changed")):
            with self.assertRaisesRegex(ValueError, "Source changed"):
                subject.inventory()


if __name__ == "__main__":
    unittest.main()

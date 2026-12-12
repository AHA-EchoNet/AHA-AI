import unittest

from knowledge import split_for
from samtale_probe import pilot_candidates


class CandidateChecks(unittest.TestCase):
    def test_isolation_and_thresholds(self):
        rows = []
        for source in range(100):
            for i in range(10):
                rows.append(dict(source_file_id=str(source), speaker_id=str(source),
                                 file_name=f"{source}/{i}", orthography="bm",
                                 transcription=f"Her er en syntetisk setning med mange ord i opptak {source} del {i}"))
        groups = pilot_candidates(rows)
        self.assertEqual(groups, pilot_candidates(reversed(rows)))
        self.assertEqual(len(groups), 13)
        self.assertEqual(sum(len(g["segments"]) for g in groups), 121)
        for group in groups:
            self.assertEqual(group["split"], split_for(group["group_id"]))
            self.assertNotEqual(group["split"], "test")
            self.assertFalse(group["training_approved"])
            self.assertNotIn("syntetisk", str(group))
        for row in rows:
            row["speaker_id"] = "shared"
        self.assertEqual(len(pilot_candidates(rows)), 1)
        for row in rows:
            row["orthography"] = "nn"
        self.assertEqual(pilot_candidates(rows), [])

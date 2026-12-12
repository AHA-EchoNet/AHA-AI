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

    def test_extended_inventory(self):
        from samtale_probe import extend_review, review_flags
        self.assertIn("possible_contact_or_identifier", review_flags("Telefon 123 45 678."))
        self.assertIn("possible_personal_detail", review_flags("Jeg heter Ola."))
        rows = [dict(source_file_id=str(s), speaker_id=str(s), file_name=f"{s}/{i}",
                     orthography="bm", transcription=f"Dette er en lang syntetisk tekst fra opptak {s} og del {i}.")
                for s in range(100) for i in range(20)]
        original = pilot_candidates(rows)
        rows.append(dict(rows[0], file_name="extra", transcription="Jeg heter Ola. " + rows[0]["transcription"]))
        groups, stats = extend_review(rows, original)
        self.assertEqual(stats["records"], {"train": 800, "validation": 200})
        names = {item["file_name"] for g in groups for item in g["segments"]}
        self.assertEqual(len(names), 1000)
        self.assertNotIn("extra", names)
        self.assertTrue(all(item["file_name"] in names for g in original for item in g["segments"]))
        self.assertTrue(all(not g["training_approved"] and g["split"] != "test" for g in groups))

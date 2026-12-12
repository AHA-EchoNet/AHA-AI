import unittest
from samtale_probe import profile


def row(i, speaker, source):
    return dict(file_name=str(i), speaker_id=speaker, source_file_id=source,
                transcription="Dette er en prøve", orthography="bm")


class SamtaleTests(unittest.TestCase):
    def test_transitive_groups(self):
        result = profile([row(0,"a","x"), row(1,"b","x"), row(2,"b","y")])
        self.assertEqual(result["groups"], 1)
        self.assertEqual(result["provisional_words"]["train"], 12)
        self.assertEqual(result["words"], {"nb": 12})

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            profile([row(0,"a","x")] * 2)

    def test_repeated_long_text(self):
        rows = [row(i,str(i),str(i)) for i in range(3)]
        for entry in rows:
            entry["transcription"] = "ord " * 20
        self.assertEqual(profile(rows)["groups"], 1)

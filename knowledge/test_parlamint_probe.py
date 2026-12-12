import unittest
from parlamint_probe import meeting


class ParliamentaryTests(unittest.TestCase):
    def test_language_and_notes(self):
        xml = b'<TEI xmlns="http://www.tei-c.org/ns/1.0"><text xml:lang="nb"><body><div><u who="#s"><seg>To ord<note>hidden</note> til</seg></u><u xml:lang="nn"><seg>Eg veit</seg></u></div></body></text></TEI>'
        _, counts, words = meeting(xml)
        self.assertEqual(words, {"nb": 3, "nn": 2})
        self.assertEqual(counts["speeches"], 2)
        self.assertEqual(counts["with_speaker"], 1)

    def test_reject_declarations(self):
        with self.assertRaises(ValueError):
            meeting(b'<!DOCTYPE TEI><TEI/>')

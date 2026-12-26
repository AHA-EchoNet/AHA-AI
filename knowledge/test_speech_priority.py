import unittest
import json
from knowledge import split_for
from pilot_triage import sha
from speech_priority import index_metadata, prioritize


def recordings(split, count):
    return [str(i) for i in range(1000)
            if split_for("nb-samtale:" + str(i)) == split][:count]


def pair(recording, speaker, index, text=None):
    text = text or (f"Dette er en fiktiv samtale om en kulturhistorisk utstilling "
                    f"med eksempel {recording} og nummer {index} i en test.")
    name = f"{recording}-{index}"
    row = dict(file_name=name, source_file_id=recording, speaker_id=speaker,
               transcription=text, orthography="nb")
    group = "nb-samtale:" + recording
    item = dict(source="speech", group=group, split=split_for(group),
                locator=name, language_hint="nb", text=text, sha256=sha(text), flags=[])
    return row, item


class SpeechPriorityTests(unittest.TestCase):
    def test_balanced_and_private(self):
        pairs = [pair(rec, "speaker-" + rec, i)
                 for split, n in (("train", 6), ("validation", 3))
                 for rec in recordings(split, n) for i in range(6)]
        items = [i for _, i in pairs]
        chosen, ordered, report = prioritize(items, index_metadata(r for r, _ in pairs))
        self.assertEqual(report["priority_records"], {"train": 20, "validation": 4})
        self.assertCountEqual(ordered, items)
        self.assertEqual(ordered[:24], chosen)
        for value in (pairs[0][0]["speaker_id"], items[0]["text"], items[0]["sha256"]):
            self.assertNotIn(value, json.dumps(report))
        self.assertFalse(report["consent_verified"])

    def test_shared_speaker_rejected_even_when_flagged(self):
        a = pair(recordings("train", 1)[0], "same", 1)
        b = pair(recordings("validation", 1)[0], "same", 2,
                 "Jeg heter Eksempel og dette er en fiktiv samtale.")
        with self.assertRaisesRegex(ValueError, "crosses"):
            prioritize([a[1], b[1]], index_metadata([a[0], b[0]]))

    def test_missing_or_changed_provenance(self):
        row, item = pair(recordings("train", 1)[0], "one", 1)
        for metadata in ({}, index_metadata([dict(row, transcription="changed")])):
            with self.assertRaises(ValueError):
                prioritize([item], metadata)
        with self.assertRaises(ValueError):
            index_metadata([row, row])

    def test_flags_excluded_but_inventory_kept(self):
        rec = recordings("train", 1)[0]
        a = pair(rec, "one", 1)
        b = pair(rec, "one", 2, "Jeg heter Eksempel og dette er en fiktiv samtale.")
        chosen, ordered, report = prioritize([a[1], b[1]], index_metadata([a[0], b[0]]))
        self.assertEqual(chosen, [a[1]])
        self.assertCountEqual(ordered, [a[1], b[1]])
        self.assertEqual(report["warning_counts"]["possible_personal_detail"], 1)


if __name__ == "__main__":
    unittest.main()

import unittest
from pilot_priority import build
from test_speech_priority import pair, recordings
from speech_priority import index_metadata
from pilot_decisions import reconcile
from test_municipal_priority import item as municipal_item, groups as municipal_groups
from test_literature_priority import item as literary_item, groups as literary_groups


class UnifiedPriorityTests(unittest.TestCase):
    def test_complete_queue_prioritizes_both_sources_without_approvals(self):
        items = [literary_item(g, i) for g in literary_groups("train", 6) for i in range(10)]
        items += [literary_item(g, i, path="reserve.xml") for g in literary_groups("validation", 3) for i in range(5)]
        items += [municipal_item(g, i) for s, n in (("train", 12), ("validation", 3))
                  for g in municipal_groups(s, n) for i in range(6)]
        pairs = [pair(rec, "speaker-" + rec, i) for split, n in (("train", 6), ("validation", 3))
                 for rec in recordings(split, n) for i in range(6)]
        items.extend(i for _, i in pairs)
        reviewed, report = build(items, {"book.xml"}, index_metadata(r for r, _ in pairs))
        self.assertEqual(report["prioritized"], 120)
        self.assertEqual(report["speech"]["priority_records"], {"train": 20, "validation": 4})
        self.assertEqual(report["total"], len(items))
        self.assertEqual(report["literature"]["validation_reserve_records"], 8)
        self.assertTrue(all(r["decision"] == "pending" for r in reviewed))
        self.assertEqual(len(reconcile(items, reviewed)["decisions"]), len(items))
        self.assertEqual(reviewed[-1]["item"]["source"], "speech")


if __name__ == "__main__":
    unittest.main()

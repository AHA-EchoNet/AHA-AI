import unittest
from pilot_priority import build
from pilot_decisions import reconcile
from test_municipal_priority import item as municipal_item, groups as municipal_groups
from test_literature_priority import item as literary_item, groups as literary_groups


class UnifiedPriorityTests(unittest.TestCase):
    def test_complete_queue_prioritizes_both_sources_without_approvals(self):
        items = [literary_item(g, i) for g in literary_groups("train", 6) for i in range(10)]
        items += [literary_item(g, i, path="reserve.xml") for g in literary_groups("validation", 3) for i in range(5)]
        items += [municipal_item(g, i) for s, n in (("train", 12), ("validation", 3))
                  for g in municipal_groups(s, n) for i in range(6)]
        items.append(municipal_item(municipal_groups("train", 1)[0], 200, source="speech"))
        reviewed, report = build(items, {"book.xml"})
        self.assertEqual(report["prioritized"], 96)
        self.assertEqual(report["total"], len(items))
        self.assertEqual(report["literature"]["validation_reserve_records"], 8)
        self.assertTrue(all(r["decision"] == "pending" for r in reviewed))
        self.assertEqual(len(reconcile(items, reviewed)["decisions"]), len(items))
        self.assertEqual(reviewed[-1]["item"]["source"], "speech")


if __name__ == "__main__":
    unittest.main()

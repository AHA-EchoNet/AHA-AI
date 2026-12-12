import unittest
from knowledge import split_for
from literature_priority import eligible_paths, prioritize, summary
from pilot_triage import sha
from pilot_decisions import prepare, reconcile


def groups(split, n):
    return [f"author:{i}" for i in range(1000) if split_for(f"author:{i}") == split][:n]


def item(group, index, source="literature", path="book.xml", text=None):
    text = text or f"This is a fictional passage for review number {group} and sequence {index}. It is not approved."
    return dict(source=source, group=group, split=split_for(group),
                locator=[path, index], language_hint="nb", text=text,
                sha256=sha(text), flags=[])


class LiteraturePriorityTests(unittest.TestCase):
    def test_full_queue_preserved_and_group_balance(self):
        rows = [item(g, i) for s, n in (("train", 6), ("validation", 3))
                for g in groups(s, n) for i in range(12)]
        rows.append(item(groups("train", 1)[0], 100, source="municipal"))
        selected, ordered = prioritize(rows, {"book.xml"})
        self.assertEqual(len(selected), 48)
        self.assertEqual(len(ordered), len(rows))
        self.assertEqual({r["sha256"] for r in rows}, {r["sha256"] for r in ordered})
        self.assertEqual(ordered[:48], selected)
        self.assertEqual(summary(rows, selected, {"book.xml"}, "fixture")["priority_records"],
                         {"train": 40, "validation": 8})
        self.assertTrue(all(r["decision"] == "pending" for r in prepare(ordered)))
        self.assertEqual(len(reconcile(rows, prepare(ordered))["decisions"]), len(rows))

    def test_excludes_unmatched_and_privacy_flags(self):
        group = groups("train", 1)[0]
        red = item(group, 1, text="Jeg heter Eksempel og dette er en fiktiv personopplysning.")
        unmatched = item(group, 2, path="other.xml")
        ok = item(group, 3)
        selected, ordered = prioritize([red, unmatched, ok], {"book.xml"})
        self.assertEqual(selected, [ok])
        self.assertEqual(set(r["sha256"] for r in ordered), {r["sha256"] for r in [red, unmatched, ok]})

    def test_no_quota_filling_by_duplicates_or_single_author(self):
        rows = [item(groups("train", 1)[0], i) for i in range(12)]
        chosen, _ = prioritize(rows, {"book.xml"})
        self.assertEqual(len(chosen), 8)
        with self.assertRaises(ValueError):
            prioritize(rows + [rows[0]], {"book.xml"})

    def test_eligibility_requires_title_author_and_ungrouped_work(self):
        row = dict(archive_path="ok.xml", alternative_title_candidate=True,
                   author_exact=True, grouped=False, parser_passages=12)
        variants = [row, dict(row, archive_path="bad.xml", author_exact=False),
                    dict(row, archive_path="group.xml", grouped=True),
                    dict(row, archive_path="empty.xml", parser_passages=0)]
        self.assertEqual(eligible_paths({"works": variants}), {"ok.xml"})


if __name__ == "__main__":
    unittest.main()

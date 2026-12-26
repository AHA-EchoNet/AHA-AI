import json
import unittest
from knowledge import split_for
from municipal_priority import prioritize, warnings, summary
from pilot_triage import sha
from pilot_decisions import prepare, reconcile


def groups(split, n):
    return [f"municipal:{i}" for i in range(1000) if split_for(f"municipal:{i}") == split][:n]


def item(group, i, *, text=None, lang="nb", source="municipal"):
    text = text or f"Kommunen vurderer et fiktivt tiltak for bedre offentlig belysning i område {group} med alternativ {i} i denne øvelsen."
    return dict(source=source, group=group, split=split_for(group), locator=[group, i],
                language_hint=lang, text=text, sha256=sha(text), flags=[])


class MunicipalPriorityTests(unittest.TestCase):
    def test_balanced_selection_preserves_inventory(self):
        rows = [item(g, i) for s, n in (("train", 12), ("validation", 3))
                for g in groups(s, n) for i in range(6)]
        chosen, ordered, screened = prioritize(rows)
        self.assertEqual(len(chosen), 48)
        self.assertCountEqual(rows, ordered)
        self.assertEqual(ordered[:48], chosen)
        self.assertEqual(summary(rows, chosen, screened, "fixture")["priority_records"],
                         {"train": 40, "validation": 8})
        self.assertEqual(len(reconcile(rows, prepare(ordered))["decisions"]), len(rows))

    def test_sensitive_ocr_and_short_flags(self):
        self.assertIn("sensitive_case_signal", warnings("Et fiktivt eksempel med fødselsnummer og øvrige ord."))
        self.assertIn("possible_ocr_damage", warnings("En fiktiv tekst med |||| feil."))
        self.assertIn("too_few_words", warnings("Kort tekst."))

    def test_excludes_warnings_other_language_and_other_source(self):
        g = groups("train", 1)[0]
        rows = [item(g, 0), item(g, 1, lang="nn"), item(g, 2, source="literature"),
                item(g, 3, text="Dette er en fiktiv og taushetsbelagt sak om en person og skal ikke prioriteres.")]
        chosen, ordered, screened = prioritize(rows)
        self.assertEqual(chosen, rows[:1])
        self.assertCountEqual(rows, ordered)
        self.assertEqual(screened["bokmal_unconfirmed"], 1)
        self.assertEqual(screened["sensitive_case_signal"], 1)

    def test_group_cap_duplicates_and_aggregate_privacy(self):
        rows = [item(groups("train", 1)[0], i) for i in range(10)]
        chosen, _, screened = prioritize(rows)
        self.assertEqual(len(chosen), 4)
        with self.assertRaises(ValueError):
            prioritize(rows + rows[:1])
        report = json.dumps(summary(rows, chosen, screened, "fixture"))
        self.assertNotIn(rows[0]["text"], report)
        self.assertNotIn(rows[0]["group"], report)
        self.assertNotIn(rows[0]["sha256"], report)


if __name__ == "__main__":
    unittest.main()

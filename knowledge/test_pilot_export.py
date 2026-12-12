import json
import unittest
from hashlib import sha256
from knowledge import split_for, normalize
from pilot_decisions import prepare
from pilot_export import export


class PilotExport(unittest.TestCase):
    def setUp(self):
        self.items = []
        for n, source in enumerate(("speech", "municipal", "literature")):
            text = f"Øvelse {n}"
            group = next(str(i) for i in range(1000) if split_for(str(i)) ==
                         ("validation" if n == 1 else "train"))
            self.items.append(dict(source=source, group=group, split=split_for(group),
                                   text=text, sha256=sha256(text.encode()).hexdigest(),
                                   flags=["repetition"] if not n else [], locator=[source, n],
                                   language_hint="nb"))
        self.rows = prepare(self.items)
        for row, choice in zip(self.rows, ("accept", "reject", "pending")):
            row.update(decision=choice, reviewer="Test", rights_basis="Synthetic",
                       checks=dict.fromkeys(row["checks"], True), reason="Test")

    def run_export(self):
        return export(self.items, self.rows, confirm_public_content=True)

    def test_only_accepted(self):
        self.assertEqual(normalize(json.loads(self.run_export()))["text"], "Øvelse 0")

    def test_preserve_validation(self):
        self.rows[1]["decision"] = "accept"
        self.rows[2]["decision"] = "accept"
        self.assertEqual([split_for(normalize(json.loads(line))["group_id"])
                          for line in self.run_export().splitlines()], ["train", "validation", "train"])

    def test_public_confirmation(self):
        with self.assertRaises(ValueError):
            export(self.items, self.rows)

    def test_flagged_without_reason(self):
        self.rows[0]["reason"] = " "
        with self.assertRaises(ValueError):
            self.run_export()

    def test_altered_inventory(self):
        self.rows[2]["item"] = dict(self.items[2], text="Changed")
        with self.assertRaises(ValueError):
            self.run_export()

    def test_empty(self):
        self.rows[0]["decision"] = "pending"
        with self.assertRaises(ValueError):
            self.run_export()

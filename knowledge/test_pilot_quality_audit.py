import copy
import json
import unittest

from knowledge import split_for
from pilot_quality_audit import audit, digest, report


LINE = "Nå går vi over den gamle broen og videre hjem."
GROUPS = {s: next("fixture:" + str(i) for i in range(1000)
                  if split_for("fixture:" + str(i)) == s)
          for s in ("train", "validation")}


def item(text=LINE, split="train", **overrides):
    row = dict(text=text, sha256=digest(text), source="literature",
               group=GROUPS[split], split=split, flags=[], language_hint="nb")
    row.update(overrides)
    return row


class QualityAuditTests(unittest.TestCase):
    def test_clean_is_not_approved(self):
        rows = audit([item()])
        self.assertEqual(rows[0]["level"], "green")
        self.assertFalse(rows[0]["training_approved"])
        self.assertFalse(report(rows)["rights_verified"])

    def test_privacy_recomputed(self):
        rows = audit([item("Jeg heter Testperson og går til butikken i dag.")])
        self.assertEqual(rows[0]["level"], "red")
        self.assertIn("possible_personal_detail", rows[0]["reasons"])

    def test_contact_recomputed(self):
        rows = audit([item("Kontakt oss via test@example.invalid dersom du har spørsmål.")])
        self.assertEqual(rows[0]["level"], "red")
        self.assertIn("possible_contact_or_identifier", rows[0]["reasons"])

    def test_unknown_flags_not_echoed(self):
        row = audit([item(flags=["private evidence"])])[0]
        self.assertEqual(row["level"], "yellow")
        self.assertIn("unknown_flag", row["reasons"])
        self.assertNotIn("private evidence", json.dumps(row))

    def test_source_and_digest(self):
        row = audit([item(source="secret", sha256="broken")])[0]
        self.assertEqual(row["level"], "red")
        self.assertEqual(row["source"], "unknown")
        self.assertIn("invalid_digest", row["reasons"])

    def test_invalid_flags(self):
        row = audit([item(flags="bad")])[0]
        self.assertIn("invalid_flags", row["reasons"])
        self.assertEqual(row["level"], "red")

    def test_cross_split_duplicate(self):
        rows = audit([item(), item(LINE.upper().replace(".", "!"), "validation")])
        for row in rows:
            self.assertEqual(row["level"], "red")
            self.assertIn("cross_split_duplicate", row["reasons"])

    def test_same_split_duplicate(self):
        rows = audit([item(), item(LINE.upper())])
        self.assertTrue(all(r["level"] == "yellow" for r in rows))
        self.assertTrue(all("duplicate_passage" in r["reasons"] for r in rows))

    def test_short_common_phrases_not_duplicates(self):
        rows = audit([item("Det var en dag."), item("Det var en dag.", "validation")])
        self.assertTrue(all("duplicate_passage" not in r["reasons"] for r in rows))

    def test_group_conflict(self):
        rows = audit([item(), item("Dette er en annen setning om en skog.", "validation",
                                   group=GROUPS["train"])])
        self.assertTrue(all("group_split_conflict" in r["reasons"] for r in rows))
        self.assertTrue(all(r["level"] == "red" for r in rows))

    def test_language_and_format(self):
        row = audit([item("Dette er en tekst med <br/> og \ufffd tegn.", language_hint="und")])[0]
        self.assertEqual(row["level"], "yellow")
        self.assertTrue({"possible_markup", "possible_encoding_damage",
                         "bokmal_unconfirmed"} <= set(row["reasons"]))

    def test_empty_text(self):
        self.assertEqual(audit([item(" ")])[0]["level"], "red")

    def test_no_mutation_and_no_text_in_output(self):
        data = [item(), item("Jeg heter Testperson og er på vei hjem.")]
        before = copy.deepcopy(data)
        rows = audit(data)
        self.assertEqual(data, before)
        payload = json.dumps({"rows": rows, "summary": report(rows)})
        self.assertNotIn("Testperson", payload)
        self.assertNotIn("fixture:", payload)
        self.assertNotIn(LINE, payload)

    def test_synthetic_batch_totals(self):
        data = [item("Dette er en syntetisk setning med nummer %s." % n)
                for n in range(410)]
        rows = audit(data)
        summary = report(rows)
        self.assertEqual(summary["total"], 410)
        self.assertEqual(summary["levels"], {"green": 410, "yellow": 0, "red": 0})
        self.assertEqual(summary["training_approved"], 0)
        self.assertFalse(summary["training_started"])

    def test_large_duplicate_group(self):
        rows = audit([item()] * 10000)
        self.assertEqual(report(rows)["levels"]["yellow"], 10000)

    def test_integrated_language_bundle(self):
        from pilot_quality_audit import audit_bundle
        data = [item("Thi han kunde ikke gaa efter dem."),
                item("Jeg heter Testperson og er på vei hjem.", source="speech")]
        before = copy.deepcopy(data)
        bundle = audit_bundle(data)
        self.assertEqual(data, before)
        self.assertEqual(bundle["summary"]["version"], "4.2")
        self.assertEqual(bundle["summary"]["language_profile"]["registers"],
                         {"literary": 1, "spoken": 1})
        self.assertIn("historical_spelling_context",
                      bundle["rows"][0]["language_profile"]["review_prompts"])
        self.assertEqual(bundle["rows"][1]["level"], "red")
        self.assertFalse(bundle["rows"][0]["training_approved"])
        self.assertNotIn("Testperson", json.dumps(bundle))
        self.assertNotIn("Thi", json.dumps(bundle))

    def test_integrated_empty_bundle(self):
        from pilot_quality_audit import audit_bundle
        bundle = audit_bundle(iter(()))
        self.assertEqual(bundle["summary"]["total"], 0)
        self.assertEqual(bundle["rows"], [])
        self.assertEqual(bundle["summary"]["language_profile"]["registers"], {})

    def test_integrated_content_bundle(self):
        from pilot_quality_audit import audit_bundle
        data = [item("Skog og fjell er en del av vår natur."),
                item("Skole og elever. Skog og fjell.", source="speech")]
        before = copy.deepcopy(data)
        bundle = audit_bundle(data)
        self.assertEqual(data, before)
        self.assertEqual(bundle["summary"]["content_profile"]["total"], 2)
        self.assertEqual(bundle["rows"][0]["content_profile"]["primary_topic"],
                         "nature_environment")
        self.assertEqual(bundle["rows"][1]["content_profile"]["topic_status"],
                         "ambiguous")
        self.assertFalse(bundle["rows"][0]["training_approved"])
        self.assertNotIn("Skog og fjell", json.dumps(bundle))

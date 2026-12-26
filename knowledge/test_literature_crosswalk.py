import copy
import json
import unittest
from literature_crosswalk import match, aggregate, validate_catalogue, FORMAT
from literature_archive_probe import PINNED_SHA256
from literature_intake import digest
from test_literature_intake import tar


def work(title="Example", hint="book.xml"):
    return dict(author_id="author", author="Example Author", title=title,
                publisher_xml_basename_hint=hint, archive_path=None,
                xml_sha256=None, training_approved=False,
                redistribution_approved=False, public_content=False)


def catalogue(*works):
    return dict(format=FORMAT, mode="metadata_only",
                archive_sha256=PINNED_SHA256, works=list(works))


def document(title="Example", author="Example Author"):
    return (f'<TEI xml:lang="nb"><teiHeader><fileDesc><titleStmt><title>{title}</title>'
            f'<author>{author}</author></titleStmt></fileDesc></teiHeader>'
            '<text><body><p>This is a fictional test passage and not a source text.</p>'
            '<p>Another fictional sentence for parser validation in a deliberately long example with sufficient characters to pass the pilot threshold.</p>'
            '</body></text></TEI>').encode()


class LiteratureCrosswalkTests(unittest.TestCase):
    def check(self, entries, *works):
        raw = tar(entries)
        return match(raw, catalogue(*works), expected_sha=digest(raw))

    def test_exact_binding_without_approval(self):
        report = self.check([("nested/book.xml", document())], work())
        row = report["works"][0]
        self.assertEqual(row["status"], "metadata_match_candidate")
        self.assertEqual(row["archive_path"], "nested/book.xml")
        self.assertEqual(row["xml_sha256"], digest(document()))
        self.assertEqual(row["language_hint"], "nb")
        self.assertEqual(row["parser_passages"], 2)
        self.assertEqual(row["pilot_length_candidates"], 1)
        self.assertFalse(row["edition_verified"])
        self.assertFalse(row["training_approved"])

    def test_title_or_author_conflict(self):
        for data in (document(title="Other"), document(author="Other Author")):
            row = self.check([("book.xml", data)], work())["works"][0]
            self.assertEqual(row["status"], "metadata_review_required")

    def test_front_and_bibliographic_candidates_remain_unapproved(self):
        data = document(title="Digital edition").replace(
            b"</titleStmt>", b"</titleStmt><sourceDesc><bibl><title>Example!</title></bibl></sourceDesc>").replace(
            b"<text><body>", b"<text><front><titlePage><docTitle><titlePart>Example</titlePart></docTitle></titlePage></front><body>")
        row = self.check([("book.xml", data)], work())["works"][0]
        self.assertFalse(row["title_exact"])
        self.assertTrue(row["alternative_title_candidate"])
        self.assertEqual(set(row["title_fields_match"]), {"bibliography", "front_title", "front_title_part"})
        self.assertEqual(row["status"], "metadata_review_required")
        self.assertFalse(row["edition_verified"])
        self.assertFalse(row["training_approved"])

    def test_body_mentions_and_longer_title_do_not_match(self):
        data = document(title="Example sequel").replace(
            b"<text><body>", b"<text><body><p>Example</p>")
        row = self.check([("book.xml", data)], work())["works"][0]
        self.assertFalse(row["alternative_title_candidate"])
        self.assertEqual(row["title_fields_match"], [])

    def test_missing_ambiguous_and_no_hint(self):
        report = self.check([("a/book.xml", document()), ("b/book.xml", document())],
                            work(), work("Missing", "missing.xml"), work("No hint", None))
        self.assertEqual([r["status"] for r in report["works"]],
                         ["ambiguous_basename", "missing", "no_hint"])

    def test_blocked_document(self):
        row = self.check([("book.xml", b"<broken>")], work())["works"][0]
        self.assertEqual(row["status"], "parser_blocked")

    def test_aggregate_does_not_disclose_metadata(self):
        report = self.check([("private/book.xml", document())], work())
        output = json.dumps(aggregate(report))
        for secret in ("book.xml", "Example Author", "Example", "private/", digest(document())):
            self.assertNotIn(secret, output)
        self.assertEqual(aggregate(report)["training_approved"], 0)

    def test_reject_stale_archive(self):
        with self.assertRaisesRegex(ValueError, "digest"):
            match(tar([("book.xml", document())]), catalogue(work()))

    def test_reject_unsafe_catalogue(self):
        for altered in (dict(work(), training_approved=True),
                        dict(work(), archive_path="book.xml"),
                        work(hint="../book.xml"), work(hint="a\\book.xml")):
            with self.assertRaises(ValueError):
                validate_catalogue(catalogue(altered))
        with self.assertRaises(ValueError):
            validate_catalogue(catalogue(work(), work("Other", "BOOK.XML")))


if __name__ == "__main__":
    unittest.main()

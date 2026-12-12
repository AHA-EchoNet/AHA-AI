import json
import unittest
from literature_archive_probe import report
from test_literature_intake import tar,xml,A,B

class PublicProbeTests(unittest.TestCase):
    def test_aggregate_only_and_conservation(self):
        raw=tar([("secret-work-title.xml",A),("different-work.xml",B)])
        r=report(raw)
        self.assertEqual(r["eligible_xml_documents"],2)
        self.assertEqual(r["eligible_passages"],3)
        self.assertEqual(sum(r["passage_length_bands"].values()),3)
        self.assertEqual(r["excluded_passages_in_eligible_documents"],1)
        self.assertFalse(r["source_text_exported"])
        self.assertEqual(r["training_approved"],0)
        for forbidden in ("secret-work-title","fiktiv setning","EDITORIAL SECRET","xml_sha256","selected_indices"):
            self.assertNotIn(forbidden,json.dumps(r))
    def test_duplicates_across_nonidentical_documents(self):
        text="En fiktiv setning med flere ord."
        a=xml("<p>"+text+"</p>")
        b=xml("<div><p>"+text+"</p><p>Et annet lengre avsnitt i verket.</p></div>")
        r=report(tar([("a.xml",a),("b.xml",b),("a-copy.xml",a)]))
        self.assertEqual(r["eligible_passages"],3)
        self.assertEqual(r["distinct_passage_hashes"],2)
        self.assertEqual(r["exact_repeated_passages"],1)
        self.assertEqual(r["blocked_by_reason"],{"duplicate_xml":1})
    def test_invalid_xml_is_aggregate_only(self):
        r=report(tar([("secret-file.xml",b"<broken>")]))
        self.assertEqual(r["eligible_passages"],0)
        self.assertEqual(r["status"],"no_eligible_passages")
        self.assertEqual(r["blocked_xml_documents"],1)
        self.assertNotIn("secret-file",json.dumps(r))
    def test_rejection_details_preserve_quarantine(self):
        documents = [
            b'<TEI><text><group><text><body/></text></group></text></TEI>',
            b'<TEI><text><body/><body/></text></TEI>',
            b'<!DOCTYPE TEI SYSTEM "secret"><TEI><text/></TEI>',
            b'<!DOCTYPE TEI [<!ENTITY hidden "secret">]><TEI/>',
            b'<!DOCTYPE TEI []><TEI/>',
            b'<TEI xmlns="http://www.tei-c.org/ns/1.0"><text><body xmlns=""/></text></TEI>',
        ]
        result = report(tar([(f"secret-{i}.xml", data) for i, data in enumerate(documents)]))
        self.assertEqual(result["rejection_details"], {
            "multiple_direct_bodies": 1, "missing_body": 1,
            "multiple_declarations": 1, "internal_subset_marker": 1,
            "different_body_namespace": 1,
        })
        self.assertEqual(result["blocked_by_reason"]["no_eligible_passages"], 1)
        self.assertEqual(result["blocked_xml_documents"], len(documents))
        self.assertEqual(result["eligible_passages"], 0)
        self.assertNotIn("secret", json.dumps(result))

    def test_grouped_works_are_separate_and_cannot_be_approved_together(self):
        from literature_intake import FLAGS, export_rows, passages, review_queue
        from literature_context_profile import blocks
        leaf = '<text><front><p>Excluded introductory material.</p></front><body><p>Separate fictional passage.</p></body></text>'
        for namespace in ("", ' xmlns="http://www.tei-c.org/ns/1.0"'):
            data = f'<TEI{namespace}><text><group>{leaf}<group>{leaf}</group></group></text></TEI>'.encode()
            rows, _ = passages(data, include_segments=True)
            self.assertEqual([row["work_index"] for row in rows], [1, 2])
            self.assertEqual([len(batch) for batch in blocks(rows)], [1, 1])
            raw = tar([("group.xml", data)])
            review = review_queue(raw)
            review["works"][0].update(dict.fromkeys(FLAGS, True))
            with self.assertRaisesRegex(ValueError, "individual rights"):
                list(export_rows(raw, review))

    def test_ambiguous_groups_are_blocked(self):
        for content in ("<body/><group/>", "<group><text><body/><body/></text></group>",
                        '<group><text><body xmlns="foreign"/></text></group>'):
            data = f"<TEI><text>{content}</text></TEI>".encode()
            self.assertEqual(report(tar([("group.xml", data)]))["blocked_xml_documents"], 1)

    def test_quality_profile_is_aggregate_only(self):
        def document(author, language, text):
            return (f'<TEI xml:lang="{language}"><teiHeader><fileDesc><titleStmt>'
                    f'<author>{author}</author></titleStmt><publicationStmt><availability>'
                    '<licence>secret</licence></availability></publicationStmt></fileDesc>'
                    f'</teiHeader><text><body><p>{text}</p></body></text></TEI>').encode()
        phrase = "Jeg mig ogsaa ikke " * 5
        raw = tar([("a.xml", document("Private Name", "nob", phrase)),
                   ("b.xml", document("Other Name", "nn", phrase.upper() + "!")),
                   ("c.xml", document("Other Name", "unknown", "Eg har ikkje sett dette før."))])
        result = report(raw)
        q = result["quality"]
        self.assertEqual(q["declared_language_words"], {"nb": 20, "nn": 20, "other": 6})
        self.assertEqual(q["rights_fields_documents"], {"licence": 3})
        self.assertEqual(q["distinct_author_labels"], 2)
        self.assertEqual(q["normalized_repeated_passages"], 1)
        self.assertEqual(q["long_repeats_outside_first_document"], 1)
        self.assertEqual(q["largest_split_group_documents"], 3)
        self.assertEqual(q["spelling_counts"]["ogsaa"], 10)
        self.assertNotIn("private name", json.dumps(result).lower())
        self.assertNotIn("secret", json.dumps(result))

    def test_spelling_signals_and_abstention(self):
        from collections import Counter
        from literature_archive_probe import spelling_profile
        self.assertEqual(spelling_profile(Counter(["meg"] * 90)), "uncertain")
        for label, forms in [("older", "mig dig efter"), ("bokmal", "meg deg etter"),
                             ("nynorsk", "eg ikkje kva"), ("dialect", "æ mæ dokker"),
                             ("mixed", "meg deg etter mig dig efter")]:
            self.assertEqual(spelling_profile(Counter(forms.split() * 5)), label)

    def test_one_substitution_screen(self):
        from literature_archive_probe import near_repeat
        tokens = list(map(str, range(20)))
        for position in (0, 19):
            index = {}
            self.assertFalse(near_repeat(tokens, "a", index))
            self.assertFalse(near_repeat(tokens, "b", index))
            changed = tokens.copy()
            changed[position] = "changed"
            self.assertFalse(near_repeat(changed, "a", index))
            self.assertTrue(near_repeat(changed, "b", index))
            self.assertFalse(near_repeat(changed[:-1], "b", index))

    def test_front_author_review(self):
        def document(label):
            return (f'<TEI><teiHeader><fileDesc><titleStmt><author>Secret Author</author>'
                    f'</titleStmt></fileDesc></teiHeader><text><front><titlePage><docAuthor>{label}'
                    '</docAuthor></titlePage></front><body><p>This sentence has enough characters.</p>'
                    '</body></text></TEI>').encode()
        result = report(tar([("a.xml", document("SECRET AUTHOR")),
                             ("b.xml", document("Other Author"))]))
        self.assertEqual(result["quality"]["front_author_review"], {"agreement": 1, "conflict": 1})
        self.assertNotIn("secret author", json.dumps(result).lower())

    def test_reject_unsafe_archive(self):
        with self.assertRaises(ValueError):report(tar([("../outside.xml",A)]))
if __name__=="__main__":unittest.main()

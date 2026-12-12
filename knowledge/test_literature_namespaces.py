import json
import unittest
from literature_intake import passages,parse_document,LiteratureSchemaError,review_queue,export_rows
from literature_archive_probe import report
from test_literature_intake import A,B,tar

class LiteratureNamespaceTests(unittest.TestCase):
    def test_equivalent_namespaced_and_plain_tei(self):
        plain=A.replace(b' xmlns="http://www.tei-c.org/ns/1.0"',b'')
        self.assertEqual(passages(plain),passages(A))
        _,removed,layout=parse_document(plain)
        self.assertFalse(removed)
        self.assertEqual(layout,"unnamespaced")
    def test_external_dtd_removed_for_plain_tei(self):
        plain=B.replace(b' xmlns="http://www.tei-c.org/ns/1.0"',b'')
        raw=b'<!DOCTYPE TEI SYSTEM "https://example.invalid/tei.dtd">\n'+plain
        self.assertEqual(passages(raw),passages(B))
        _,removed,layout=parse_document(raw)
        self.assertTrue(removed)
        self.assertEqual(layout,"unnamespaced")
    def test_mixed_namespaces_blocked(self):
        for raw in (A.replace(b'<hi>',b'<hi xmlns="">'),
                    A.replace(b' xmlns="http://www.tei-c.org/ns/1.0"',b'').replace(b'<hi>',b'<hi xmlns="urn:other">')):
            with self.assertRaisesRegex(LiteratureSchemaError,"mixed_body_namespace"):
                passages(raw)
    def test_plain_body_does_not_admit_other_roots(self):
        with self.assertRaisesRegex(LiteratureSchemaError,"unsupported_xml_root"):
            passages(b'<other><text><body><p>Not a TEI document.</p></body></text></other>')
    def test_counts_words_and_excludes_editorial_text(self):
        plain=A.replace(b' xmlns="http://www.tei-c.org/ns/1.0"',b'')
        rows,_=passages(plain)
        r=report(tar([("secret.xml",plain)]))
        self.assertEqual(r["eligible_passages"],len(rows))
        self.assertEqual(r["word_count"],sum(p["word_count"] for p in rows))
        self.assertGreater(r["word_count"],0)
        self.assertEqual(r["schema_diagnostics"],{"unnamespaced_no_dtd":1})
        self.assertNotIn("SECRET",json.dumps(r))
        self.assertEqual(r["training_approved"],0)
    def test_prior_review_format_not_accepted(self):
        raw=tar([("a.xml",A)])
        q=review_queue(raw)
        self.assertEqual(q["format"],"aha-literature-review-v2")
        q["format"]="aha-literature-review-v1"
        with self.assertRaisesRegex(ValueError,"metadata mismatch"):
            export_rows(raw,q)
if __name__=="__main__":unittest.main()

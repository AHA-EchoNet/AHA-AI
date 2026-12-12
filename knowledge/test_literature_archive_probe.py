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
            "grouped_texts": 1, "multiple_direct_bodies": 1, "missing_body": 1,
            "multiple_declarations": 1, "internal_subset_marker": 1,
            "different_body_namespace": 1,
        })
        self.assertEqual(result["blocked_xml_documents"], len(documents))
        self.assertEqual(result["eligible_passages"], 0)
        self.assertNotIn("secret", json.dumps(result))

    def test_reject_unsafe_archive(self):
        with self.assertRaises(ValueError):report(tar([("../outside.xml",A)]))
if __name__=="__main__":unittest.main()

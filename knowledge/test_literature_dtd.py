import json
import unittest
from literature_intake import passages,parse_document,LiteratureSchemaError,review_queue
from literature_archive_probe import report
from test_literature_intake import xml,tar,A

class LiteratureDTDTests(unittest.TestCase):
    def add_dtd(self,dtd):
        return dtd.encode()+b"\n"+A
    def test_simple_external_declaration_is_removed_not_loaded(self):
        for dtd in ('<!DOCTYPE TEI SYSTEM "https://example.invalid/no.dtd">',
                    '<!DOCTYPE TEI PUBLIC "-//EXAMPLE//DTD TEI//EN" "file:///no/such/file.dtd">'):
            raw=b'<?xml version="1.0" encoding="UTF-8"?>\n<!-- public fixture -->\n'+self.add_dtd(dtd)
            body,removed,layout=parse_document(raw)
            self.assertEqual(layout,"namespaced")
            self.assertTrue(removed)
            self.assertEqual(passages(raw),passages(A))
    def test_reject_internal_subset_entities_and_duplicate_doctype(self):
        for dtd in ('<!DOCTYPE TEI [<!ENTITY secret SYSTEM "file:///etc/passwd">]>',
                    '<!DOCTYPE TEI [<!ENTITY x "expansion">]>',
                    '<!DOCTYPE TEI SYSTEM "a.dtd"><!DOCTYPE TEI SYSTEM "b.dtd">',
                    '<!DOCTYPE other SYSTEM "a.dtd">'):
            with self.assertRaisesRegex(LiteratureSchemaError,"unsafe_or_unsupported_dtd"):
                passages(self.add_dtd(dtd))
    def test_no_entity_resolution(self):
        raw=self.add_dtd('<!DOCTYPE TEI SYSTEM "https://example.invalid/no.dtd">').replace(b"fiktiv",b"&external;")
        with self.assertRaisesRegex(LiteratureSchemaError,"xml_parse_error"):
            passages(raw)
    def test_fixed_diagnostics_without_leakage(self):
        r=report(tar([("secret.xml",self.add_dtd('<!DOCTYPE TEI SYSTEM "https://example.invalid/no.dtd">')),
                      ("different.xml",b"<TEI><text><body/></text></TEI>"),
                      ("broken.xml",b"<sensitive>")]))
        self.assertEqual(r["schema_diagnostics"],{"namespaced_external_dtd_removed":1,"unnamespaced_no_dtd":1,"xml_parse_error":1})
        self.assertEqual(r["xml_documents"],3)
        self.assertEqual(r["eligible_xml_documents"],1)
        self.assertEqual(r["blocked_by_reason"],{"no_eligible_passages":1,"xml_parse_error":1})
        self.assertNotIn("secret.xml",json.dumps(r))
        self.assertNotIn("sensitive",json.dumps(r))
    def test_unsafe_declaration_not_accepted_after_root(self):
        with self.assertRaisesRegex(LiteratureSchemaError,"unsafe_or_unsupported_dtd"):
            passages(A.replace(b"<teiHeader>",b'<!DOCTYPE TEI SYSTEM "x.dtd"><teiHeader>'))
if __name__=="__main__":unittest.main()

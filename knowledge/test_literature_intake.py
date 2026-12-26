import copy
import io
import tarfile
import unittest
import tempfile
from pathlib import Path
from literature_intake import review_queue,export_rows,passages,write_private,digest
from knowledge import normalize,split_for

def xml(body):
    return ('<TEI xmlns="http://www.tei-c.org/ns/1.0"><teiHeader><note>HEADER SECRET</note></teiHeader>'
            '<text><front><p>FRONT MATTER SHOULD NOT BE IMPORTED.</p></front><body>'+body+
            '</body><back><p>BACK MATTER SHOULD NOT BE IMPORTED.</p></back></text></TEI>').encode()
A=xml('<div><p>Dette er en <hi>fiktiv</hi> setning.<note>EDITORIAL SECRET</note> Den har flere ord.</p>'
      '<p>Et avsnitt med <choice><orig>gammel</orig><reg>ny</reg></choice> tekst.</p>'
      '<lg><l>En fiktiv verselinje med mange ord.</l></lg></div>')
B=xml('<p>Et annet fiktivt verk med en lengre setning.</p>')
def tar(entries):
    f=io.BytesIO()
    with tarfile.open(fileobj=f,mode="w:gz") as t:
        for name,data in entries:
            info=tarfile.TarInfo(name);info.size=len(data)
            t.addfile(info,io.BytesIO(data))
    return f.getvalue()

class LiteratureTests(unittest.TestCase):
    def setUp(self):self.raw=tar([("books/a.xml",A),("books/b.xml",B)])
    def approved(self):
        r=review_queue(self.raw)
        for i,w in enumerate(r["works"]):
            w.update(title="Fiktivt verk",author_id="author-test",work_id="work-"+str(i),language="nb",
                     rights="Test fixture only",reviewer="Fixture reviewer",source_url="https://example.invalid/test",
                     group_id="literature-author-test",selected_indices=[w["passages"][0]["index"]],
                     training_approved=True,redistribution_approved=True,public_content=True)
        return r
    def test_body_only_and_ambiguous_passages(self):
        rows,excluded=passages(A)
        self.assertEqual([p["index"] for p in rows],[1,3])
        self.assertEqual(excluded,1)
        self.assertEqual(rows[0]["text"],"Dette er en fiktiv setning. Den har flere ord.")
        self.assertNotIn("SECRET",str(rows))
    def test_queue_no_text_or_approval(self):
        r=review_queue(self.raw)
        self.assertEqual(len(r["works"]),2)
        self.assertEqual(r["candidate_passages"],3)
        self.assertEqual(r["archive_sha256"],digest(self.raw))
        self.assertNotIn("fiktiv setning",str(r))
        self.assertTrue(all(not w["training_approved"] for w in r["works"]))
        with self.assertRaisesRegex(ValueError,"No explicitly approved"):export_rows(self.raw,r)
    def test_approved_rows_use_same_author_group_and_origin(self):
        rows=export_rows(self.raw,self.approved())
        self.assertEqual(len(rows),2)
        self.assertEqual(len({r["group_id"] for r in rows}),1)
        self.assertEqual(len({split_for(r["group_id"]) for r in rows}),1)
        for r in rows:
            self.assertEqual(normalize(r)["evidence"][0]["origin"]["passage_sha256"],r["origin"]["passage_sha256"])
    def test_reject_partial_approval_and_stale_hash(self):
        r=self.approved();r["works"][0]["public_content"]=False
        with self.assertRaisesRegex(ValueError,"Partial"):export_rows(self.raw,r)
        r=self.approved();r["works"][0]["passages"][0]["sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"Stale"):export_rows(self.raw,r)
        r=self.approved();r["archive_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"mismatch"):export_rows(self.raw,r)
    def test_same_author_must_not_cross_groups(self):
        r=self.approved();r["works"][1]["group_id"]="another"
        with self.assertRaisesRegex(ValueError,"grouping"):export_rows(self.raw,r)
    def test_archive_traversal_and_duplicate_rejected(self):
        for entries in [[("../evil.xml",A)],[("a.xml",A),("a.xml",B)]]:
            with self.assertRaises(ValueError):review_queue(tar(entries))
    def test_dtd_and_bad_xml_blocked_not_extracted(self):
        r=review_queue(tar([("valid.xml",A),("bad.xml",b'<!DOCTYPE x [<!ENTITY x "PRIVATE_DTD_SENTINEL">]><x/>')]))
        self.assertEqual(len(r["works"]),1)
        self.assertEqual(len(r["blocked"]),1)
        self.assertEqual(r["blocked"][0]["path"], "bad.xml")
        self.assertEqual(r["blocked"][0]["reason"], "unsafe_or_unsupported_dtd")
        self.assertEqual(r["works"][0]["path"], "valid.xml")
        self.assertNotIn("PRIVATE_DTD_SENTINEL",str(r))
    def test_private_output_no_overwrite_or_worktree(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);repo=p/"repo";repo.mkdir();(repo/".git").mkdir()
            with self.assertRaises(ValueError):write_private(repo/"review.json","{}")
            out=p/"review.json";write_private(out,"{}")
            with self.assertRaises(FileExistsError):write_private(out,"{}")
if __name__=="__main__":unittest.main()

import json
from pathlib import Path
import shutil
import tempfile
import unittest

from role_source import ANNOTATION_FORMAT, answer_from_record, answer_unmarked_record, sha
from freeze_corpus import freeze
from knowledge import split_for

DEMO=Path(__file__).resolve().parents[2]/"knowledge"/"examples"/"demo.jsonl"
TEXT="Åsa åpnet esken. Rune åpnet ikke døren."


class RoleSourceTests(unittest.TestCase):
    def setup_bundle(self, root, text=TEXT):
        record = next(json.loads(line) for line in DEMO.read_text(encoding="utf-8").splitlines()
                      if json.loads(line)["kind"] == "place")
        record.update(id="quote-test-user-source",title="Fiktiv kildetekst",
                      group_id=next(g for i in range(100)
                                    if split_for(g:=f"quote-source-{i}")=="train"),
                      origin={"record_key":"demo:note:13","claim_ids":["demo:q:open"]})
        record["content"]={"text":text}
        source = root/"source.jsonl"
        source.write_text(json.dumps(record,ensure_ascii=False)+"\n",encoding="utf-8")
        out = root/"corpus"
        meta=freeze([DEMO,source],out,demo=True)
        bundle={"format":ANNOTATION_FORMAT,"corpus_id":meta["corpus_id"],
                "record_id":record["id"],"text_sha256":sha(text.encode("utf-8")),
                "spans":[{"start":text.index(word),"end":text.index(word)+len(word),
                          "role":role,"text":word}
                         for word,role in (("Åsa","p"),("esken","o"),("Rune","p"),("døren","o"))]}
        return out,bundle

    def test_answer_uses_exact_source_and_preserves_locator_without_exam_data(self):
        with tempfile.TemporaryDirectory() as d:
            out,bundle = self.setup_bundle(Path(d))
            shutil.rmtree(out/"trainer")
            shutil.rmtree(out/"evaluation")
            with self.assertRaisesRegex(ValueError,"explicitly opt"):
                answer_from_record(out,bundle,"Hvem åpnet?")
            result=answer_from_record(out,bundle,"Hvem åpna?",allow_demo=True)
            self.assertEqual(result["answer"],"Åsa")
            self.assertEqual(result["quote"],"Åsa åpnet esken.")
            self.assertEqual(result["citations"],[
                {"url":"https://example.invalid/aha-demo","revision":"demo-v1",
                 "origin":{"claim_ids":["demo:q:open"],"record_key":"demo:note:13"}}])
            result=answer_from_record(out,bundle,"Hvem fant?",allow_demo=True)
            self.assertEqual(result["status"],"not_in_source")
            self.assertNotIn("answer",result)

    def test_tampered_index_annotation_and_foreign_record_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            out,bundle = self.setup_bundle(Path(d))
            foreign={**bundle,"record_id":"absent"}
            r=answer_from_record(out,foreign,"Hvem åpnet?",allow_demo=True)
            self.assertEqual(r["status"],"not_in_retrieval")
            foreign={**bundle,"corpus_id":"0"*64}
            with self.assertRaisesRegex(ValueError,"corpus checksum"):
                answer_from_record(out,foreign,"Hvem åpnet?",allow_demo=True)
            with self.assertRaisesRegex(ValueError,"text checksum"):
                answer_from_record(out,{**bundle,"text_sha256":"0"*64},"Hvem åpnet?",allow_demo=True)
            bundle["spans"][0]["text"]="Asa"
            with self.assertRaisesRegex(ValueError,"exact source"):
                answer_from_record(out,bundle,"Hvem åpnet?",allow_demo=True)
            with (out/"retrieval"/"search.jsonl").open("ab") as f:
                f.write(b" ")
            with self.assertRaisesRegex(ValueError,"index checksum"):
                answer_from_record(out,bundle,"Hvem åpnet?",allow_demo=True)

    def test_automatic_lookup_keeps_provenance_without_opening_exam(self):
        with tempfile.TemporaryDirectory() as d:
            out,bundle = self.setup_bundle(Path(d))
            shutil.rmtree(out/"trainer")
            shutil.rmtree(out/"evaluation")
            args=(out,bundle["corpus_id"],bundle["record_id"])
            with self.assertRaisesRegex(ValueError,"explicitly opt"):
                answer_unmarked_record(*args,"Hvem åpna?")
            a=answer_unmarked_record(*args,"Hvem åpna?",allow_demo=True)
            m=answer_from_record(out,bundle,"Hvem åpna?",allow_demo=True)
            self.assertEqual(a["span_mode"],"automatic-narrow-v1")
            for key in ("status","answer","quote","citations","corpus_id","record_id"):
                self.assertEqual(a[key],m[key])
            with (out/"retrieval"/"search.jsonl").open("ab") as f:
                f.write(b" ")
            with self.assertRaisesRegex(ValueError,"index checksum"):
                answer_unmarked_record(*args,"Hvem åpna?",allow_demo=True)

    def test_time_limited_source_never_cites_an_unsupported_general_answer(self):
        text="Åsa åpnet ikke esken før pausen. Rune lukket døren."
        with tempfile.TemporaryDirectory() as d:
            out,bundle = self.setup_bundle(Path(d),text)
            a=answer_unmarked_record(out,bundle["corpus_id"],bundle["record_id"],
                                     "Hvem åpnet ikke?",allow_demo=True)
            m=answer_from_record(out,bundle,"Hvem åpnet ikke?",allow_demo=True)
            for result in (a,m):
                self.assertEqual((result["status"],result["reason"]),
                                 ("unsupported","time_scope_required"))
                self.assertNotIn("answer",result)
                self.assertNotIn("citations",result)

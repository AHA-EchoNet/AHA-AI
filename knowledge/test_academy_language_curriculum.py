import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from academy_language_curriculum import inspect_source, build
from source_review import approved_export
from test_library_readiness import LANG, IDIOM, REV
from test_source_review import RAW


def item(kind):
    repo,path = {
        "language":("EchoNetAHA/AHA-EchoNet","knowledge/sprakbibliotek/intake.nb.json"),
        "idiom":("EchoNetAHA/AHA-EchoNet","knowledge/klisjebibliotek/nb.json"),
        "writing":("Paradispartiet/Skrivekunstakademiet","fag/skrivekunst/undervisning.md"),
    }[kind]
    return dict(adapter=kind,repository=repo,revision=REV,path=path,
                git_blob={"language":"b","idiom":"c","writing":"d"}[kind]*40)


class LanguageCurriculumTests(unittest.TestCase):
    def test_language_lanes_are_advisory(self):
        doc=json.loads(LANG)
        doc["entries"][0]["lexical"]=dict(word_classes=["noun"],domains=["test"],
            classification_status="ordklasse_kildekontrollert",etymology="Private fictional explanation",
            etymology_sources=["fixture"])
        raw=json.dumps(doc).encode()
        q,r=inspect_source(raw,item("language"))
        self.assertEqual(r["candidates"],1)
        self.assertEqual(r["lanes"]["source_checked_word_class"],1)
        self.assertEqual(r["lanes"]["etymology_candidate"],1)
        self.assertNotIn("Private fictional explanation",json.dumps(r))
        with self.assertRaisesRegex(ValueError,"No explicitly approved"):
            approved_export(raw,q)

    def test_idiom_drafts_not_promoted(self):
        q,r=inspect_source(IDIOM,item("idiom"))
        self.assertEqual(r["candidates"],2)
        self.assertEqual(r["lanes"]["editorial_review_required"],1)
        self.assertTrue(all(v["training_approved"] is False for v in q["entries"].values()))

    def test_writing_subject_preserves_source_queue(self):
        q,r=inspect_source(RAW,item("writing"))
        self.assertEqual(r["lanes"],{"subject:skrivekunst":2,"teaching_passage":2})
        self.assertEqual(len(q["passages"]),2)
        self.assertNotIn("Originalt testavsnitt",json.dumps(r))

    def test_pinned_batch_and_duplicate_guard(self):
        items=[item(k) for k in ("language","idiom","writing")]
        plan=dict(format="aha-private-review-plan-v1",sources=items)
        raw={i["git_blob"]:r for i,r in zip(items,[LANG,IDIOM,RAW])}
        checkouts={i["repository"]:Path(".") for i in items}
        with tempfile.TemporaryDirectory() as td, patch("academy_language_curriculum.read_blob",
                side_effect=lambda checkout,rev,path,blob:raw[blob]):
            out=Path(td)/"report.json"
            report=build(plan,checkouts,out)
            self.assertEqual(report["files"],3)
            self.assertEqual(report["candidates"],5)
            self.assertEqual(sum(report["lane_combinations"].values()),5)
            self.assertEqual(report["lane_combinations"]["subject:skrivekunst+teaching_passage"],2)
            self.assertEqual(report["training_approved"],0)
            self.assertEqual(out.stat().st_mode & 0o777,0o600)
            self.assertNotIn("secret source text",out.read_text())
            with self.assertRaises(FileExistsError):
                build(plan,checkouts,out)
            with self.assertRaises(ValueError):
                build(dict(plan,sources=items+items[:1]),checkouts,Path(td)/"bad.json")
            self.assertFalse((Path(td)/"bad.json").exists())

    def test_joint_language_coverage(self):
        doc=json.loads(LANG)
        doc["entries"][0]["lexical"]=dict(word_classes=["noun"],domains=["test"],
            classification_status="ordklasse_kildekontrollert")
        _,r=inspect_source(json.dumps(doc).encode(),item("language"))
        self.assertEqual(r["lane_combinations"],{
            "definition+domain_candidate+source_checked_word_class+word_class_candidate":1})
        self.assertEqual(sum(r["lane_combinations"].values()),r["candidates"])
        self.assertEqual(r["training_approved"],0)

    def test_joint_writing_coverage(self):
        _,r=inspect_source(RAW,item("writing"))
        self.assertEqual(r["lane_combinations"],{"subject:skrivekunst+teaching_passage":2})

    def test_actual_review_plan_uses_supported_pinned_sources(self):
        from source_review import source_identity
        p=Path(__file__).with_name("academy-language-review-plan-6.5.json")
        doc=json.loads(p.read_text())
        self.assertEqual(len(doc["sources"]),38)
        self.assertEqual(len({r["git_blob"] for r in doc["sources"]}),38)
        for r in doc["sources"]:
            source_identity(r["adapter"],r["repository"],r["revision"],r["path"])
            self.assertRegex(r["git_blob"],r"^[a-f0-9]{40}$")


if __name__=="__main__":
    unittest.main()

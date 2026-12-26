import copy
import json
import unittest
from academy_source_worksheet import municipal_sheet,speech_sheet,summary,MUNICIPAL_SHA
from pilot_quality_audit import digest
from knowledge import split_for
from speech_priority import index_metadata
from test_speech_priority import pair,recordings


class SourceWorksheetTests(unittest.TestCase):
    def setUp(self):
        self.document=next("fictional-document-"+str(i) for i in range(1000)
                           if split_for("municipal:"+digest("fictional-document-"+str(i)))=="train")
        group="municipal:"+digest(self.document)
        self.text="Kommunen vurderer et fiktivt tiltak for bedre offentlig belysning med flere mulige alternativer i denne øvelsen."
        self.row=dict(source="municipal",group=group,split="train",locator=[self.document,1],
                      text=self.text,sha256=digest(self.text),language_hint="nb",flags=[])

    def reader(self,path,page_observer):
        page_observer(self.document,1,"nb",self.text)
        return {"archive_sha256":MUNICIPAL_SHA}

    def test_municipal_replay_pending_and_private(self):
        sheet=municipal_sheet(None,[self.row],reader=self.reader)
        self.assertEqual(sheet["rows"][0]["item"],self.row)
        self.assertEqual(sheet["rows"][0]["decision"],"pending")
        self.assertFalse(any(sheet["rows"][0]["checks"].values()))
        report=summary(sheet)
        self.assertEqual(report["exact_passages_replayed"],1)
        for private in (self.document,self.text,self.row["sha256"]):
            self.assertNotIn(private,json.dumps(report))

    def test_municipal_rejects_changed_text_locator_and_pin(self):
        altered=copy.deepcopy(self.row)
        altered["text"]+=" Dette er endret."
        altered["sha256"]=digest(altered["text"])
        for row in (altered,dict(self.row,locator=[self.document,2]),dict(self.row,language_hint="nn")):
            with self.assertRaises(ValueError):
                municipal_sheet(None,[row],reader=self.reader)
        def wrong(path,page_observer):
            self.reader(path,page_observer)
            return {"archive_sha256":"0"*64}
        with self.assertRaises(ValueError):
            municipal_sheet(None,[self.row],reader=wrong)

    def test_municipal_sensitive_and_duplicate_blocked(self):
        text="Dette er en fiktiv tekst som omtaler en taushetsbelagt sak og flere andre forhold i kommunen."
        with self.assertRaises(ValueError):
            municipal_sheet(None,[dict(self.row,text=text,sha256=digest(text))],reader=self.reader)
        with self.assertRaises(ValueError):
            municipal_sheet(None,[self.row,self.row],reader=self.reader)

    def test_speech_exact_and_private(self):
        m,r=pair(recordings("train",1)[0],"fictional-speaker",1)
        sheet=speech_sheet([r],index_metadata([m]))
        self.assertEqual(sheet["rows"][0]["item"],r)
        self.assertEqual(sheet["rows"][0]["metadata_orthography"],m["orthography"])
        self.assertIsInstance(sheet["rows"][0]["orthography"],dict)
        self.assertFalse(sheet["consent_verified"])
        self.assertFalse(sheet["audio_reviewed"])
        self.assertEqual(sheet["rows"][0]["decision"],"pending")
        report=json.dumps(summary(sheet))
        for private in (m["speaker_id"],r["locator"],r["text"],r["sha256"]):
            self.assertNotIn(private,report)

    def test_speech_changed_transcript_and_split_overlap_blocked(self):
        m,r=pair(recordings("train",1)[0],"same",1)
        with self.assertRaises(ValueError):
            speech_sheet([r],index_metadata([dict(m,transcription="Changed")]))
        n,s=pair(recordings("validation",1)[0],"same",2)
        with self.assertRaises(ValueError):
            speech_sheet([r,s],index_metadata([m,n]))


if __name__=="__main__":
    unittest.main()

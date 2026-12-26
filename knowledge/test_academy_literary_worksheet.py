import copy
import json
import unittest
from academy_literary_worksheet import worksheet,summary
from literature_intake import digest,passages
from literature_crosswalk import match
from knowledge import split_for
import test_literature_crosswalk as fixtures


class LiteraryWorksheetTests(unittest.TestCase):
    def setUp(self):
        # Choose a fictional author whose deterministic group is not held out.
        name=next("Example Author "+str(i) for i in range(1000)
                  if split_for("literature:"+digest(("example author "+str(i)).encode()))!="test")
        group="literature:"+digest(name.casefold().encode())
        self.data=fixtures.document(author=name)
        self.path="nested/book.xml"
        self.raw=fixtures.tar([(self.path,self.data)])
        self.pin=digest(self.raw)
        self.crosswalk=match(self.raw,fixtures.catalogue(dict(fixtures.work(),author=name)),expected_sha=self.pin)
        p=passages(self.data)[0][1]
        self.items=[dict(source="literature",group=group,split=split_for(group),
                         locator=[self.path,p["index"]],language_hint="nb",text=p["text"],
                         sha256=p["sha256"],flags=[])]

    def build(self):
        return worksheet(self.raw,self.items,self.crosswalk,expected_sha=self.pin)

    def test_exact_source_and_no_approval(self):
        sheet=self.build()
        w=sheet["works"][0]
        self.assertEqual(w["xml_sha256"],digest(self.data))
        self.assertEqual(w["titles"],["Example"])
        self.assertEqual(w["passages"][0]["item"],self.items[0])
        self.assertEqual(w["passages"][0]["decision"],"pending")
        self.assertFalse(any(w["passages"][0]["checks"].values()))
        self.assertFalse(w["edition_verified"])
        self.assertFalse(w["rights_verified"])
        self.assertEqual(summary(sheet)["exact_passages_replayed"],1)
        self.assertEqual(summary(sheet)["training_approved"],0)

    def test_aggregate_does_not_disclose_source_details(self):
        result=json.dumps(summary(self.build()))
        for value in (self.path,self.items[0]["text"],self.items[0]["sha256"],self.items[0]["group"],"Example Author"):
            self.assertNotIn(value,result)

    def test_modified_text_with_matching_digest_is_rejected(self):
        self.items[0]["text"]="This is an altered fictional passage that is not present in the source at the selected location."
        self.items[0]["sha256"]=digest(self.items[0]["text"].encode())
        with self.assertRaises(ValueError):
            self.build()

    def test_wrong_locator_and_wrong_member_pin(self):
        before=copy.deepcopy(self.items)
        self.items[0]["locator"][1]=999
        with self.assertRaises(ValueError):
            self.build()
        self.items=before
        self.crosswalk["works"][0]["xml_sha256"]="0"*64
        with self.assertRaises(ValueError):
            self.build()

    def test_wrong_author_group_and_language(self):
        before=copy.deepcopy(self.items)
        group=next("wrong:"+str(i) for i in range(1000) if split_for("wrong:"+str(i))==self.items[0]["split"])
        self.items[0]["group"]=group
        with self.assertRaises(ValueError):
            self.build()
        self.items=before
        self.items[0]["language_hint"]="nn"
        with self.assertRaises(ValueError):
            self.build()


if __name__=="__main__":
    unittest.main()

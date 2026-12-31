import unittest
from places import fields,pieces,windows


class PlaceText(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual(list(pieces(["  To   ord\n\nA\u030a",None])),["To ord","Å"])

    def test_prose_only(self):
        d=fields(dict(id="x",lat=2,desc="Kort",fagverk=dict(article=["Lang"],source_urls=["url"])))
        self.assertEqual([t for v in d.values() for t in pieces(v)],["Lang","Kort"])

    def test_window(self):
        t="en to tre fire fem seks sju åtte ni ti elleve tolv"
        self.assertEqual(len(list(windows(t))),1)
        self.assertTrue(set(windows(t))&set(windows("Start. "+t.upper()+"!")))
        self.assertFalse(list(windows("for kort")))

    def test_invalid(self):
        with self.assertRaises(TypeError):
            list(pieces({"unexpected":"field"}))

    def test_freeze(self):
        from editorial import freeze
        rev="a"*40
        row=dict(id="p",words=70,sha256="b"*64)
        approval=dict(sha256=row["sha256"],editorial=True,sources=True,rights=True,
                      privacy=True,overlap=True,split="train",reviewer="test")
        self.assertEqual(len(freeze([row],rev,{"p":approval})["items"]),1)
        for change in (dict(split="test"),dict(rights=False),dict(sha256="changed"),dict(overlap=False)):
            self.assertFalse(freeze([row],rev,{"p":approval|change})["items"])
        self.assertFalse(freeze([row],rev,{})["items"])

    def test_history_labels(self):
        self.assertEqual(fields({"history_layers":["label",{"summary":"Text"}]})["history"],["Text"])

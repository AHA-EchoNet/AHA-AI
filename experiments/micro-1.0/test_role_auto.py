import unittest

from role_auto import answer_unmarked, infer_spans


class RoleAutoTests(unittest.TestCase):
    def test_exact_unmarked_spans_and_supporting_quote(self):
        a="Før pausen hentet Eirin den blå koppen."
        b="Kompasset hentet Torgeir ikke."
        scene="  "+a+"   "+b+"  "
        spans=infer_spans(scene)
        self.assertEqual([(s["role"],s["text"]) for s in spans],
                         [("p","Eirin"),("o","den blå koppen"),("o","Kompasset"),("p","Torgeir")])
        for s in spans:
            self.assertEqual(scene[s["start"]:s["end"]],s["text"])
        pos=answer_unmarked(scene,"Hva henta noen?")
        self.assertEqual((pos["answer"],pos["quote"]),("den blå koppen",a))
        neg=answer_unmarked(scene,"Hvem hentet ikke?")
        self.assertEqual((neg["answer"],neg["quote"]),("Torgeir",b))

    def test_order_does_not_affect_answer_and_conflicts_have_no_guess(self):
        a="Åse løfta veska."
        b="Om morgenen løftet Rolf ikke koppen."
        for scene in (a+" "+b,b+" "+a):
            with self.subTest(scene=scene):
                result=answer_unmarked(scene,"Hvem løftet?")
                self.assertEqual(result.get("answer"),"Åse")
                self.assertEqual(result.get("quote"),a)
        scene=(a+" "+b).replace(" ikke "," ")
        result=answer_unmarked(scene,"Hva løfta noen?")
        self.assertEqual(result["status"],"ambiguous")
        self.assertNotIn("answer",result)
        self.assertEqual(answer_unmarked(scene,"Hvem åpnet?")["status"],"not_in_source")

    def test_ordinary_capitalization_is_not_enough_to_guess_a_person(self):
        tail=" Signe lukket vinduet."
        unsupported=(
            "Bedriften åpnet døren.", "Zorina åpnet døren.",
            "Han åpnet døren.", "Alvar åpnet Skansen.",
            "Alvar sa at Tora åpnet døren.", "Alvar åpnet ikke bare døren.",
            "Alvar åpnet [o:døren].", "Alvar ville åpne døren.",
            "Alvar åpnet døren. Tora ventet.",
        )
        for scene in unsupported:
            with self.subTest(scene=scene):
                r=answer_unmarked(scene+tail,"Hvem åpnet?")
                self.assertEqual(r["status"],"unsupported")
                self.assertNotIn("answer",r)
        self.assertEqual(answer_unmarked("Signe lukket vinduet.","Hvem lukket?")["status"],
                         "unsupported")

    def test_capitalized_object_is_not_a_name_and_longer_name_is_exact(self):
        scene="Den gamle boka åpnet Anne Lise Gran. Rolf åpnet ikke esken."
        r=answer_unmarked(scene,"Hvem åpnet?")
        self.assertEqual(r.get("answer"),"Anne Lise Gran")
        r=answer_unmarked(scene,"Hva åpnet noen?")
        self.assertEqual(r.get("answer"),"Den gamle boka")

    def test_time_suffix_is_kept_as_a_separate_scope(self):
        scene="Mina hentet esken i går. Kaja hentet ikke posen før pausen."
        r=answer_unmarked(scene,"Hva henta noen?")
        self.assertEqual((r["answer"],r["quote"]),("esken","Mina hentet esken i går."))
        r=answer_unmarked(scene,"Hva hentet noen ikke?")
        self.assertEqual((r["status"],r["reason"]),("unsupported","time_scope_required"))
        self.assertNotIn("answer",r)

    def test_unmarked_time_limit_survives_fronting_and_sentence_order(self):
        other="Rune lukket døren."
        for neg in ("Åsa åpnet ikke esken før pausen.",
                    "Før pausen åpnet Åsa ikke esken."):
            for scene in (neg+" "+other,other+" "+neg):
                result=answer_unmarked(scene,"Hvem åpna ikke?")
                self.assertEqual(result.get("reason"),"time_scope_required")
                self.assertNotIn("answer",result)

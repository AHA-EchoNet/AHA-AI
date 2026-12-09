import unittest

from role_evidence import source_answer


class RoleEvidenceTests(unittest.TestCase):
    def check(self, scene, question, status, word=None):
        result = source_answer(scene,question)
        self.assertEqual(result["status"],status,result)
        if status == "answered":
            self.assertEqual(result["answer"],word)
            self.assertIn(word,result["quote"])
        else:
            self.assertNotIn("answer",result)
        return result

    def test_swap_actor_and_keep_actual_source_quote(self):
        a = "[p:Alvar] hentet [o:rullen]. [p:Eirin] hentet ikke [o:arkivet]."
        b = "[p:Alvar] hentet ikke [o:rullen]. [p:Eirin] hentet [o:arkivet]."
        r = self.check(a,"Hvem hentet?","answered","Alvar")
        self.assertEqual(r["quote"],"Alvar hentet rullen.")
        self.check(b,"Hvem hentet?","answered","Eirin")
        self.check(b,"Hva hentet noen?","answered","arkivet")
        self.check(b,"Hvem hentet ikke?","answered","Alvar")

    def test_time_object_fronting_and_limited_variant_lexicon(self):
        scene = "[o:termosen] henta [p:Åshild] før pausen. Senere fant [p:Jorunn] [o:skissen]."
        self.check(scene,"Hvem hentet?","answered","Åshild")
        self.check(scene,"Hva fant noen?","answered","skissen")
        self.check(scene,"Hvem løftet?","not_in_source")

    def test_missing_and_ambiguous_are_not_forced_choices(self):
        scene = "[p:Randi] løftet [o:brettet]. [p:Petter] løftet [o:pennen]."
        r = self.check(scene,"Hvem løfta?","ambiguous")
        self.assertEqual(r["quotes"],["Randi løftet brettet.","Petter løftet pennen."])
        self.check(scene,"Hvem løftet ikke?","not_in_source")
        negative = "[p:Randi] løftet ikke [o:brettet]. [p:Petter] løftet ikke [o:pennen]."
        self.check(negative,"Hvem løftet?","not_in_source")
        self.check(negative,"Hvem løftet ikke?","ambiguous")

    def test_preserves_the_scope_of_a_negative(self):
        other = "[p:Rune] lukket [o:døren]."
        for scoped in (
            "[p:Åsa] åpnet ikke [o:esken] før pausen.",
            "Før pausen åpnet [p:Åsa] ikke [o:esken].",
            "[o:Esken] åpnet [p:Åsa] ikke i går.",
        ):
            for scene in (scoped+" "+other,other+" "+scoped):
                for question in ("Hvem åpna ikke?","Hva åpnet noen ikke?"):
                    with self.subTest(scene=scene,question=question):
                        r=self.check(scene,question,"unsupported")
                        self.assertEqual(r["reason"],"time_scope_required")
                self.check(scene,"Hvem åpnet?","not_in_source")
        plain = "[p:Åsa] åpnet ikke [o:esken]."
        self.check(plain+" "+other,"Hvem åpnet ikke?","answered","Åsa")
        other_neg = "[p:Rune] lukket ikke [o:døren] i går."
        self.check(plain+" "+other_neg,"Hvem åpnet ikke?","answered","Åsa")
        scoped_pos = "Før pausen åpnet [p:Åsa] [o:esken]."
        r=self.check(scoped_pos+" "+other,"Hvem åpnet?","answered","Åsa")
        self.assertEqual(r["quote"],"Før pausen åpnet Åsa esken.")
        mixed=plain+" [p:Rune] åpnet ikke [o:døren] før pausen."
        self.assertEqual(self.check(mixed,"Hvem åpnet ikke?","unsupported")["reason"],
                         "time_scope_required")

    def test_modal_reported_speech_extra_scope_and_bad_markup_fail_closed(self):
        tail = " [p:Arne] fant [o:nøkkelen]."
        for bad in (
            "[p:Stella] sa at hun fant [o:heftet].",
            "[p:Stella] ville finne [o:heftet].",
            "[p:Stella] fant ikke bare [o:heftet].",
            "[p:Stella] fant [o:heftet]. Så gikk hun.",
            "[p:Stella] FANT heftet.",
            "[p:Arne] fant [o:heftet].",
            "[p:Stella  Berg] fant [o:heftet].",
        ):
            with self.subTest(bad=bad):
                self.check(bad+tail,"Hvem fant?","unsupported")
        self.check("[p:Stella] fant [o:heftet]."+tail,"Hvem kan ha funnet?","unsupported")

    def test_new_pairs_and_refusals_across_action_forms(self):
        pairs = (
            ("Iver","Brit","tøykurven","rullen","flyttet","flytta"),
            ("Celine","Aksel","termosen","posen","løftet","løfta"),
            ("Ellinor","Lars","albumet","notatet","hentet","henta"),
            ("Hedda","Odd","koppen","silen","vasket","vaska"),
            ("Line","Jørgen","mappen","lokket","åpnet","åpna"),
            ("Paula","Fridtjof","vinduet","døren","lukket","lukka"),
            ("Erik","Tora","papiret","arket","mistet","mista"),
            ("Marte","Rolf","handlenettet","skjerfet","bar","bar"),
        )
        for a,b,x,y,verb,alias in pairs:
            with self.subTest(action=verb):
                first=f"[p:{a}] {verb} [o:{x}]. [p:{b}] {verb} ikke [o:{y}]."
                second=f"[p:{a}] {verb} ikke [o:{x}]. [p:{b}] {verb} [o:{y}]."
                self.check(first,f"Hvem {alias}?","answered",a)
                self.check(second,f"Hvem {alias}?","answered",b)
                self.check(first,f"Hva {alias} noen?","answered",x)
                self.check(second,f"Hva {alias} noen?","answered",y)
                self.check(first.replace(" ikke "," "),f"Hvem {alias}?","ambiguous")
                self.check(first.replace(f"[p:{a}] {verb} ",f"[p:{a}] {verb} ikke "),
                           f"Hvem {alias}?","not_in_source")
                self.check(first.replace(f"[p:{a}] {verb} ",f"[p:{a}] sa at hun {verb} "),
                           f"Hvem {alias}?","unsupported")

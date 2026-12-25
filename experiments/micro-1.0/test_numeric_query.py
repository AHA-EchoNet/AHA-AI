"""Synthetic metadata tests; no real private corpus/annotations in the repository."""
import copy,unittest
from numeric_query import identify,observation,comparison_intent,linked_comparison

def item(rid,method,quantity,target,kind,unit,version,reference):
 return dict(record_id=rid,method=method,quantity=quantity,target=target,kind=kind,unit=unit,version=version,reference=reference)
LINKS=[{"numeric_observations":[
 item("population-2022","FN WPP","verdens folketall","verden, 2100","projection","billion_people","2022","FN mellomalternativ"),
 item("population-2024","FN WPP","verdens folketall","verden, 2100","projection","billion_people","2024","FN mellomalternativ"),
 item("temperature-2024","WMO, seks datasett","rapportert global årlig temperaturanomali","verden, kalenderåret 2024","estimate","celsius_difference","2025-01-10","1850–1900"),
 item("planck","Planck, grunnleggende Lambda-CDM","Hubblekonstant","nåtidig ekspansjonsparameter H0","estimate","km_s_mpc","2020","H0"),
 item("shoes","SH0ES, lokal kefeide/SN Ia-stige","Hubblekonstant","nåtidig ekspansjonsparameter H0","measurement","km_s_mpc","2022","H0"),
 item("area-2018","SSB, kartgrunnlag i 2018-tabellen","rapportert areal av land og ferskvann","Kongeriket Norge","measurement","square_kilometer","2018","land og ferskvann, ikke hav og fjorder"),
 item("area-2026","SSB, kartgrunnlag i 2026-tabellen","rapportert areal av land og ferskvann","Kongeriket Norge","measurement","square_kilometer","2026","land og ferskvann, ikke hav og fjorder")]}]

class NumericIntentTests(unittest.TestCase):
 def test_attribution_and_specific_scope(self):
  cases=[
   ("Hvor mange mennesker anslo FN i 2022 for 2100?","population-2022"),
   ("Hvor mange mennesker regnet FN med ved slutten av dette århundret i sin framskriving fra 2024?","population-2024"),
   ("Hvilket temperaturavvik oppga WMO for kalenderåret 2024?","temperature-2024"),
   ("Hvilken beregning av universets ekspansjonsrate kom fra Plancks strålingsmålinger?","planck"),
   ("Hvilken Hubbleverdi kom SH0ES fram til med kefeider og type Ia-supernovaer?","shoes"),
   ("Hvor stort areal av land og ferskvann oppgir SSB for Kongeriket Norge i 2026-tabellen?","area-2026"),
   ("Hvor stort land- og ferskvannsareal viste den norske arealstatistikken for 2018?","area-2018")]
  for q,rid in cases:
   with self.subTest(q=q):
    found=observation(q,LINKS);self.assertIsNotNone(found);self.assertEqual(found["observation"]["record_id"],rid)
    self.assertFalse(found["truth_verified"]);self.assertFalse(found["canonical_write"]);self.assertFalse(found["approved"])
  self.assertTrue(identify(cases[1][0])["conditional"])
  self.assertTrue(identify(cases[-1][0])["conditional"])
 def test_no_unsupported_scope_or_claim(self):
  cases=[
   "Hvor mange mennesker vil faktisk bo i verden i 2100?",
   "Hvor mange mennesker anslo FN for Nigeria i 2024-modellen i 2100?",
   "Hvor mange mennesker anslo FN i 2100 for 2024?",
   "Hvor mange mennesker anslo FN i 2022 for 2100 i høyalternativet?",
   "Hvor stort temperaturavvik oppga WMO for kalenderåret 2024 i Norge?",
   "Hvor stort temperaturavvik oppga WMO i 2024?",
   "Hvor stort temperaturavvik oppga WMO for kalenderåret 2024 mot 1991-2020?",
   "Hvilken Hubbleverdi kom SH0ES fram til ved hjelp av mikrobølgebakgrunnen?",
   "Hvilken Hubbleverdi kom Planck fram til med kefeider og type Ia-supernovaer?",
   "Hvor stort areal av land og ferskvann oppgir SSB for Fastlands-Norge i 2026-tabellen?",
   "Hvor stort areal av land og ferskvann oppgir SSB for Svalbard i 2026-tabellen?",
   "Hvor stort areal av land og ferskvann oppgir SSB for Kongeriket Norge i 2028-tabellen?",
   "Hvor stort arealtall oppgir SSB i 2026-tabellen?",
   "Hvor stort areal med hav oppgir SSB for Kongeriket Norge i 2026-tabellen?",
   "Hvor stort land- og ferskvannsareal viste den norske arealstatistikken for 2018 og 2026?"]
  for q in cases:
   with self.subTest(q=q):self.assertIsNone(observation(q,LINKS))
 def test_duplicate_conflicting_annotation_fails_closed(self):
  q="Hvor stort temperaturavvik oppga WMO for 2024?"
  self.assertIsNotNone(observation(q,LINKS))
  bad=copy.deepcopy(LINKS);x=copy.deepcopy(bad[0]["numeric_observations"][2]);x["record_id"]="other";bad.append({"numeric_observations":[x]})
  self.assertIsNone(observation(q,bad))

class PairIntentTests(unittest.TestCase):
 def fixture(self):
  obs={o["record_id"]:o for o in LINKS[0]["numeric_observations"]}
  return [{"id":"area","from":"area-2018","to":"area-2026","numeric_observations":[obs["area-2018"],obs["area-2026"]]},
          {"id":"projection","from":"population-2022","to":"population-2024","numeric_observations":[obs["population-2022"],obs["population-2024"]]},
          {"id":"expansion","from":"planck","to":"shoes","numeric_observations":[obs["planck"],obs["shoes"]]}]
 def test_natural_pair_scope_and_editions(self):
  for q,l in [
    ("Hvor mye lavere var arealtallet til SSB for Kongeriket Norge i 2026 enn i 2018?","area"),
    ("Hva er forskjellen mellom FNs 2022- og 2024-framskriving for verdens folketall i 2100?","projection"),
    ("Hvor mye skilte FNs framskrivinger fra 2024 og 2022 for verdens folketall ved slutten av dette århundret?","projection"),
    ("Hva er forskjellen i beregnet Hubblekonstant fra Planck i 2020 og SH0ES i 2022?","expansion"),
    ("Sammenlign de to rapporterte Hubbleverdiene fra Planck og SH0ES.","expansion")]:
   with self.subTest(q=q):
    p=linked_comparison(q,self.fixture());self.assertIsNotNone(p);self.assertEqual(p["link_id"],l);self.assertFalse(p["approved"])
 def test_scope_mismatch_and_duplicate_links_never_select(self):
  fs=self.fixture()
  for q in [
   "Hvor mye lavere var land- og ferskvannsarealet for Fastlands-Norge ifølge SSB i 2026 enn 2018?",
   "Hva er forskjellen mellom FNs 2022- og 2024-framskriving for verdens folketall i 2050?",
   "Hva er forskjellen i beregnet Hubblekonstant fra Planck i 2022 og SH0ES i 2020?",
   "Hvor mye fysisk mindre ble Norge ifølge SSB i 2026 enn i 2018?",
   "Hvor mye lavere var land- og ferskvannsarealet for Kongeriket Norge ifølge SSB i 2026 enn 2018 og hvorfor?"]:
   with self.subTest(q=q):self.assertIsNone(linked_comparison(q,fs))
  q="Hvor stor forskjell er det mellom SSBs arealtall for Kongeriket Norge i 2018 og 2026?"
  dup=copy.deepcopy(fs[0]);dup["id"]="duplicate-proposal"
  self.assertIsNone(linked_comparison(q,fs+[dup]))

if __name__=="__main__":unittest.main()

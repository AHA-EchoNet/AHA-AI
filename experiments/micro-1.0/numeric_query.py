"""Private bounded question-intent prototype over existing exact numeric observations.
No numeric values or record IDs are encoded in this module; named providers are
aliases of explicit reviewed annotation methods. Not free semantic inference.
"""
import re,unicodedata
PROVIDERS={
 "fn wpp":r"fn(?:s| wpp)?|wpp|united nations",
 "wmo":r"wmo(?:s)?|verdens meteorologiorganisasjon(?:en)?|den meteorologiske verdensorganisasjonen",
 "copernicus era5":r"copernicus(?: era5)?|era5",
 "noaa":r"noaa(?:s)?",
 "planck":r"planck(?:s)?",
 "sh0es":r"sh0es(?:s)?",
 "cchp":r"cchp(?:s)?",
 "ssb":r"ssb(?:s)?|statistisk sentralbyrå|den norske arealstatistikken|den norske statistikken",
}
METRICS={
 "projection":r"verdens folketall|verdens befolkning|folketall(?:et)? i verden|folketallsframskriving|folketall(?:et)?|hvor mange mennesker|antall mennesker",
 "temperature":r"global(?:t|e)? temperatur(?:anomali(?:en)?|avvik(?:et)?)|temperatur(?:anomali(?:en)?|avvik(?:et)?|anslag(?:et)?)|avvik i den globale temperaturen|(?:hvor mye|hvor mange grader) varmere",
 "area":r"land- og ferskvannsareal(?:et)?|areal(?:et)? av land og ferskvatn|areal(?:et)? av land og ferskvann|arealtall(?:et)?",
 "hubble":r"hubblekonstant(?:en)?|hubble[- ]?verdi(?:en)?|h0|ekspansjonsrate(?:n)?|ekspansjonsparameter(?:en)?",
}
REPORT=r"oppga|oppgir|viste|anslo|rapporterte|regnet|forventet|framskrev|anslag(?:et)?|framskriving(?:en)?|ifølge|kom|beregnet|beregning(?:en)?"
# These small words express report attribution, not scientific details.
# An unrecognized qualifier cannot be ignored.
FILL=set("hva hvilket hvilken hvor mange stort stor mye var være verden at den det til i for på av som fra fram med ville ha om ifølge anslo beregnet rapporterte regnet forventet kom framskrev ved anslag anslaget framskriving framskrivingen utgave utgaven sammenliknet sammenlignet enn og universet universets verdi verdien tall tallet global globala oppga oppgir viste beregning beregningen kalenderåret år regnet med slutt slutten dette sin den reviderte modellen eldre nyere ved sto stod rapportert".split())
def qtext(q):
 if not isinstance(q,str) or not 8<=len(q)<=280:return None
 return " ".join(unicodedata.normalize("NFC",q).casefold().replace("–","-").split()).removesuffix("?")
def find_providers(q):
 found=[]
 for key,p in PROVIDERS.items():
  if re.search(r"(?<!\w)(?:"+p+r")(?!\w)",q):found.append(key)
 return found
def identify(question):
 q=qtext(question)
 if not q or not re.match(r"^(?:hva|hvor|hvilken|hvilket)\b",q):return None
 providers=find_providers(q)
 if len(providers)!=1:return None
 provider=providers[0]
 p=r"(?<!\w)(?:"+PROVIDERS[provider]+r")(?!\w)"
 if not re.search(r"\b(?:"+REPORT+r")\b",q):return None
 metric=[k for k,v in METRICS.items() if re.search(r"(?<!\w)(?:"+v+r")(?!\w)",q)]
 if len(metric)!=1:return None
 metric=metric[0];years=re.findall(r"(?<!\d)(?:18|19|20|21)\d{2}(?!\d)",q)
 edition=None;target=None;reference=None;qualifier=None;conditional=None
 # Explicit secondary reference question: the answer always includes the source reference.
 q=re.sub(r",? og (?:hvilken referanse brukte den|hva var sammenligningsperioden)$","",q)
 if metric=="projection":
  # Explicit semantic roles: edition near publisher or marked as an
  # edition/projection; the other year is the target. Never sort years.
  named=re.findall(p+r" i (\d{4})\b",q)
  marked=re.findall(r"\b(\d{4})[- ](?:utgave(?:n)?|framskriving(?:en)?|modellen|anslag(?:et)?)\b",q)
  marked+=re.findall(r"\b(?:framskriving(?:en)?|utgave(?:n)?|anslag(?:et)?) fra (\d{4})\b",q)
  values=set(named+marked)
  if len(values)!=1:return None
  edition=next(iter(values));candidate=[x for x in years if x!=edition]
  if len(candidate)==1 and len(years)==2:
   target=candidate[0]
   if not re.search(r"\b(?:for|i|til)(?: år)? "+target+r"\b",q):return None
  elif not candidate and len(years)==1 and re.search(r"\bslutten av (?:dette |det 21\. )?århundret\b",q):
   # A conversational phrasing cannot establish an absolute century alone.
   target="2100";conditional="Hvis du mener slutten av det 21. århundret (2100): "
  else:return None
 elif metric=="temperature":
  refs=re.findall(r"\b(\d{4})-(\d{4})\b",q)
  if len(refs)>1:return None
  if refs:
   reference="-".join(refs[0]);q_no_ref=q.replace(reference,"")
   years=re.findall(r"(?<!\d)(?:18|19|20|21)\d{2}(?!\d)",q_no_ref)
  if len(years)!=1:return None
  target=years[0]
  # "rapporterte WMO i 2024" may ask about publication date, not
  # the calendar year measured. Require a target marker rather than
  # silently use every year as the observation period.
  y=re.escape(target)
  if not (re.search(r"\bfor (?:kalenderåret )?"+y+r"\b",q)
          or re.search(r"(?:"+METRICS["temperature"]+r"|verden|temperaturen) (?:i|for) "+y+r"\b",q)
          or re.search(r"\bvar "+y+r"\b",q)):
   return None
 elif metric=="hubble":
  if len(years)>1:return None
  edition=years[0] if years else None
  if edition and not re.search(p+r" i "+re.escape(edition)+r"\b",q):return None
  qualifiers={"planck":r"strålingsmålinger|mikrobølgebakgrunnen|kosmisk mikrobølgebakgrunn",
              "sh0es":r"ved hjelp av kefeider og type ia-supernovaer|med kefeider og type ia-supernovaer|lokal avstandsstige",
              "cchp":r"med trgb-stjernekalibrering|trgb"}
  for key,pattern in qualifiers.items():
   if re.search(r"(?<!\w)(?:"+pattern+r")(?!\w)",q):
    if key!=provider or qualifier:return None
    qualifier=key
 elif metric=="area":
  if provider!="ssb" or len(years)!=1:return None
  edition=years[0]
  if not re.search(r"\bfor "+edition+r"\b|\b"+edition+r"[- ]tabellen\b",q):return None
  if re.search(r"\bkongeriket(?: norge)?\b",q):target="Kongeriket Norge"
  elif re.search(r"den norske arealstatistikken",q) and re.search(r"land- og ferskvannsareal",q):
   target="Kongeriket Norge";conditional="Hvis du sikter til SSBs total for Kongeriket Norge: "
  else:return None
  if "den norske statistikken" in q:conditional="Hvis du sikter til SSBs arealstatistikk: "
 # Explicit lexical coverage after the recognized slots. No wildcard swallows
 # wrong geographical figures, reference frames, units, causes or certainty.
 remainder=re.sub(p," ",q)
 remainder=re.sub(r"(?<!\w)(?:"+METRICS[metric]+r")(?!\w)"," ",remainder)
 if reference:
  remainder=re.sub(r"\bmot "+re.escape(reference)+r"\b"," ",remainder)
  remainder=remainder.replace(reference," ")
 if metric=="projection":remainder=re.sub(r"\bslutten av (?:dette |det 21\. )?århundret\b"," ",remainder)
 if metric=="hubble" and qualifier:remainder=re.sub(r"(?<!\w)(?:"+qualifiers[qualifier]+r")(?!\w)"," ",remainder)
 if metric=="area":remainder=re.sub(r"\bkongeriket(?: norge)?\b|\btabellen\b"," ",remainder)
 remainder=re.sub(r"(?<!\d)(?:18|19|20|21)\d{2}(?!\d)"," ",remainder)
 if any(w not in FILL for w in re.findall(r"[\w]+",remainder)):return None
 if re.search(r"[^\w\s,\-–]",remainder):return None
 return dict(provider=provider,metric=metric,edition=edition,target=target,reference=reference,qualifier=qualifier,conditional=conditional)
def observation(question,links):
 intent=identify(question)
 if not intent:return None
 matches={}
 for link in links:
  for o in link.get("numeric_observations",[]):
   method=o["method"].casefold().split(",")[0].strip()
   if method!=intent["provider"]:continue
   fields=(o["quantity"].casefold(),o["kind"],o["unit"])
   if intent["metric"]=="projection":
    if fields!=("verdens folketall","projection","billion_people") or o["version"]!=intent["edition"] or o["target"]!="verden, "+intent["target"]:continue
   elif intent["metric"]=="temperature":
    if fields!=("rapportert global årlig temperaturanomali","estimate","celsius_difference") or o["target"]!="verden, kalenderåret "+intent["target"]:continue
    if intent["reference"] and o["reference"].replace("–","-")!=intent["reference"]:continue
   elif intent["metric"]=="area":
    if fields!=("rapportert areal av land og ferskvann","measurement","square_kilometer") or o["version"]!=intent["edition"] or o["target"]!=intent["target"]:continue
   elif intent["metric"]=="hubble":
    if fields[2]!="km_s_mpc" or fields[0]!="hubblekonstant" or (intent["edition"] and o["version"]!=intent["edition"]):continue
    if intent["qualifier"] and not ({"planck":"lambda-cdm","sh0es":"kefeide/sn ia","cchp":"trgb"}[intent["qualifier"]] in o["method"].casefold()):continue
   rid=o["record_id"]
   if rid in matches and matches[rid]!=o:return None
   matches[rid]=o
 if len(matches)!=1:return None
 return dict(intent=intent,observation=next(iter(matches.values())),approved=False,truth_verified=False,canonical_write=False)

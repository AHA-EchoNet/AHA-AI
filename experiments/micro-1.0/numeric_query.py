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
 "sh0es":r"sh0es(?:s|['’])?",
 "cchp":r"cchp(?:s)?",
 "ssb":r"ssb(?:s)?|statistisk sentralbyrå|den norske arealstatistikken|den norske statistikken",
}
METRICS={
 "projection":r"verdens folketall|verdens befolkning|folketall(?:et)? i verden|folketallsframskriving|folketall(?:et)?|hvor mange mennesker|antall mennesker",
 "temperature":r"global(?:t|e)? temperatur(?:anomali(?:en)?|avvik(?:et)?)|temperatur(?:anomali(?:en)?|avvik(?:et)?|anslag(?:et)?)|avvik i den globale temperaturen|(?:hvor mye|hvor mange grader) varmere",
 "area":r"land- og ferskvannsareal(?:et)?|areal(?:et)? av land og ferskvatn|areal(?:et)? av land og ferskvann|arealtall(?:et)?",
 "hubble":r"hubblekonstant(?:en)?|hubble[- ]?verdi(?:ene|en|er)?|h0|ekspansjonsrate(?:n)?|ekspansjonsparameter(?:en)?",
}
REPORT=r"oppga|oppgir|viste|anslo|rapporterte|regnet|forventet|framskrev|anslag(?:et)?|framskriving(?:en)?|ifølge|kom|beregnet|beregning(?:en)?"
# These small words express report attribution, not scientific details.
# An unrecognized qualifier cannot be ignored.
FILL=set("hva hvilket hvilken hvor mange stort stor mye var være verden at den det til i for på av som fra fram med ville ha om ifølge anslo beregnet rapporterte regnet forventet kom framskrev ved anslag anslaget framskriving framskrivingen utgave utgaven sammenliknet sammenlignet enn og universet universets verdi verdien tall tallet global globala oppga oppgir viste beregning beregningen kalenderåret år regnet med slutt slutten dette sin den reviderte modellen eldre nyere ved sto stod rapportert".split())
def qtext(q):
 if not isinstance(q,str) or not 8<=len(q)<=280:return None
 return " ".join(unicodedata.normalize("NFC",q).casefold().replace("–","-").split()).removesuffix("?").removesuffix(".")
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

# Bounded multi-source intent. The resolver only chooses an EXISTING two-endpoint
# proposal; explicitly selected pairs containing its third source use the established dialogue operation.
# No source values, exact record IDs, or comparison results are encoded here.
PAIR_REPORT=r"temperaturavvik(?:et)?|arealtall(?:et|ene)?|rapportert(?:e)?|oppg(?:a|ir|itt|itte)|anslag(?:et|ene)?|anslo|beregn(?:et|ing(?:en|er|ene)?)|mål(?:t|ing(?:en|er|ene)?)|tabell(?:en|ene|er)?|framskriving(?:en|ene|er)?|statistikk(?:en)?|utgave(?:n|ne|r)?|verdi(?:en|er|ene)?|tall(?:et|ene)?"
PAIR_REQUEST=r"forskjell(?:en)?|differanse(?:n)?|(?:hvor mye|hvor mange) (?:mer|mindre|høyere|lavere|flere|færre)|hvilk(?:et|en) (?:av )?.{0,80} (?:høyest|lavest|størst|minst)|sammenlign(?:e)?|skil(?:ler|te)"
PAIR_FILL=FILL|set("forskjell forskjellen differanse differansen mellom mot mer mindre høyere lavere flere færre høyest lavest størst minst sammenlign sammenligne skiller skilte er etter før ny gamle gammelt opprinnelige revidert rapport rapporten rapportene rapporterte oppgitt oppgitte tallene tallverdiene måling målingene målt beregninger beregningene anslagene anslåtte utgavene utgaver framskrivingene framskrivinger tabell tabellen tabellene statistikken tabeller sine sitt sin hos de to i fra til enn endring var det hva hvor mye nye eldre år".split())
def comparison_intent(question):
 q=qtext(question)
 if not q or not re.match(r"^(?:hva|hvor|hvilken|hvilket|sammenlign)\b",q):return None
 if not re.search(r"\b(?:"+PAIR_REQUEST+r")\b",q):return None
 providers=find_providers(q)
 if not 1<=len(providers)<=2:return None
 metrics=[k for k,v in METRICS.items() if re.search(r"(?<!\w)(?:"+v+r")(?!\w)",q)]
 if len(metrics)!=1:return None
 metric=metrics[0]
 # Explicit report or table attribution. Reject claims about real-world causal
 # change (future fact, physical change, exact final truth) by lexical coverage.
 if not re.search(r"\b(?:"+PAIR_REPORT+r")\b",q):return None
 ref=None;target=None;editions=[];conditional=None;qualifier=[];provider_years={}
 refs=re.findall(r"\b(\d{4})-(\d{4})\b",q)
 if len(refs)>1:return None
 q_noref=q
 if refs:
  if metric!="temperature":return None
  ref="-".join(refs[0])
  if not re.search(r"\b(?:mot|sammenlignet med|sammenliknet med|referanse(?:n)?(?: er)?) "+re.escape(ref)+r"\b",q):return None
  q_noref=q.replace(ref,"")
 years=re.findall(r"(?<!\d)(?:18|19|20|21)\d{2}(?!\d)",q_noref)
 if metric=="projection":
  if providers!=["fn wpp"]:return None
  # Two marked edition roles and exactly one distinct target time.
  m=re.search(r"\b(\d{4})(?:-\s*|\s+)(?:og|mot|enn) (\d{4})[- ](?:framskriving(?:ene|er|en)?|utgave(?:ne|r|n)?|anslag(?:ene|et)?)\b",q)
  if not m:m=re.search(r"\b(?:framskriving(?:ene|er|en)?|utgave(?:ne|r|n)?|anslag(?:ene|et)?) fra (\d{4}) (?:og|mot|enn) (\d{4})\b",q)
  if not m:return None
  editions=list(m.groups())
  if len(set(editions))!=2:return None
  rest=[y for y in years if y not in editions]
  if len(rest)==1 and len(years)==3 and re.search(r"\b(?:for|i|til)(?: år)? "+rest[0]+r"\b",q):target="verden, "+rest[0]
  elif len(years)==2 and not rest and re.search(r"\bslutten av (?:dette |det 21\. )?århundret\b",q):
   target="verden, 2100";conditional="Hvis du mener slutten av det 21. århundret (2100): "
  else:return None
 elif metric=="area":
  if providers!=["ssb"] or len(years)!=2 or len(set(years))!=2:return None
  if re.search(r"\bkongeriket(?: norge)?\b",q):target="Kongeriket Norge"
  elif "den norske arealstatistikken" in q and re.search(r"land- og ferskvannsareal",q):
   target="Kongeriket Norge";conditional="Hvis du sikter til SSBs total for Kongeriket Norge: "
  else:return None
  if not re.search(r"\b(?:i|for|fra) "+years[0]+r"\b|\b"+years[0]+r"[- ](?:og|mot|enn|tabellen)",q):return None
  editions=years
  if "den norske statistikken" in q:conditional="Hvis du sikter til SSBs arealstatistikk: "
 elif metric=="temperature":
  if len(providers)!=2 or len(years)!=1:return None
  if not set(providers)<={"wmo","copernicus era5","noaa"}:return None
  y=years[0]
  if not re.search(r"\b(?:for|i) (?:kalenderåret )?"+y+r"\b|\bkalenderåret "+y+r"\b",q):return None
  target="verden, kalenderåret "+y
 elif metric=="hubble":
  if len(providers)!=2 or not set(providers)<={"planck","sh0es","cchp"}:return None
  if years:
   # Attribute every explicit year to its named provider; never match sorted years.
   for k in providers:
    pat=r"(?<!\w)(?:"+PROVIDERS[k]+r")(?!\w)"
    assigned=re.findall(pat+r" (?:i|fra) (\d{4})\b",q)
    if len(assigned)>1:return None
    if assigned:provider_years[k]=assigned[0]
   if sorted(provider_years.values())!=sorted(years):return None
  target="nåtidig ekspansjonsparameter H0"
 # Remove explicit slots and reject all other substantive words. This is a
 # fail-closed language interpretation, not a guess from word overlap.
 rem=q
 for key in providers:rem=re.sub(r"(?<!\w)(?:"+PROVIDERS[key]+r")(?!\w)"," ",rem)
 rem=re.sub(r"(?<!\w)(?:"+METRICS[metric]+r")(?!\w)"," ",rem)
 if ref:
  rem=re.sub(r"\b(?:mot|sammenlignet med|sammenliknet med|referanse(?:n)?(?: er)?) "+re.escape(ref)+r"\b"," ",rem)
 if metric=="area":rem=re.sub(r"\bkongeriket(?: norge)?\b"," ",rem)
 if metric=="projection":rem=re.sub(r"\bslutten av (?:dette |det 21\. )?århundret\b"," ",rem)
 rem=re.sub(r"(?<!\d)(?:18|19|20|21)\d{2}(?!\d)"," ",rem)
 if any(w not in PAIR_FILL for w in re.findall(r"[\w]+",rem)) or re.search(r"[^\w\s,\-–]",rem):return None
 return dict(metric=metric,providers=providers,target=target,editions=editions,reference=ref,provider_years=provider_years,conditional=conditional)

def metric_matches(metric,o):
 fields=o["quantity"].casefold(),o["kind"],o["unit"]
 return (fields==("verdens folketall","projection","billion_people") if metric=="projection" else
         fields==("rapportert global årlig temperaturanomali","estimate","celsius_difference") if metric=="temperature" else
         fields==("rapportert areal av land og ferskvann","measurement","square_kilometer") if metric=="area" else
         fields[0]=="hubblekonstant" and fields[2]=="km_s_mpc" if metric=="hubble" else False)

def linked_comparison(question,links):
 from itertools import combinations
 intent=comparison_intent(question)
 if not intent:return None
 matches=[]
 for link in links:
  base_ids={link["from"],link["to"]}
  if len(base_ids)!=2:continue
  third=link.get("evidence_update",{}).get("record_id")
  allowed=base_ids|({third} if third else set())
  obs=[o for o in link.get("numeric_observations",[]) if o["record_id"] in allowed]
  if not base_ids<={o["record_id"] for o in obs}<=allowed or len(obs)!=len({o["record_id"] for o in obs}):continue
  for pair in combinations(obs,2):
   ids={o["record_id"] for o in pair}
   if len(ids)!=2:continue
   if any(not metric_matches(intent["metric"],o) or o["target"]!=intent["target"] for o in pair):continue
   methods=[o["method"].casefold().split(",")[0].strip() for o in pair]
   if set(methods)!=set(intent["providers"]):continue
   if intent["editions"] and sorted(o["version"] for o in pair)!=sorted(intent["editions"]):continue
   if intent["reference"] and any(o["reference"].replace("–","-")!=intent["reference"] for o in pair):continue
   if any(intent["provider_years"].get(m,o["version"])!=o["version"] for o,m in zip(pair,methods)):continue
   matches.append(dict(intent=intent,record_ids=sorted(ids),base_record_ids=sorted(base_ids),requires_third=ids!=base_ids,
                       link_id=link["id"],approved=False,canonical_write=False,truth_verified=False))
 if len(matches)!=1:return None
 return matches[0]

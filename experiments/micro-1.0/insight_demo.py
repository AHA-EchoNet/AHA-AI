"""Compute a fixed synthetic insight preview locally using pinned V2 modules."""
import json
import subprocess
from pathlib import Path

SCRIPT=Path(__file__).resolve().parents[1]/"insight-bridge"/"chat-preview.cjs"


def load_preview(upstream):
    result=subprocess.run(["node",str(SCRIPT),str(Path(upstream).resolve())],
                          capture_output=True,check=True,timeout=20)
    if len(result.stdout)>65536:
        raise ValueError("Insight preview too large")
    data=json.loads(result.stdout)
    if (data.get("format")!="aha-chat-insight-demo-v1" or data.get("mode")!="synthetic"
            or data.get("canonical_write") is not False or data.get("model_called") is not False
            or data.get("review_required") is not True
            or data["audit"]["status"]!="structurally_consistent"
            or data["audit"]["truth_verified"] is not False
            or data["reasoning"]["truth"] is not None):
        raise ValueError("Invalid synthetic preview")
    return data

def load_dialectical_preview(upstream):
    script = SCRIPT.with_name("dialectical-chat-demo.cjs")
    result = subprocess.run(["node", str(script), str(Path(upstream).resolve())],
                            capture_output=True, check=True, timeout=20)
    if len(result.stdout) > 65536:
        raise ValueError("Dialectical preview too large")
    return validate_dialectical_preview(json.loads(result.stdout))


def validate_dialectical_preview(data):
    if (data.get("format") != "aha-dialectical-chat-demo-v1"
            or data.get("mode") != "synthetic" or data.get("reviewer") != "authored_demo"
            or any(data.get(k) is not False for k in
                   ("model_called", "truth_verified", "canonical_write", "persistent_write"))
            or data["proposal"]["semantic_value_verified"] is not False
            or data["discussion"]["trigger_ingest"] is not False
            or data["discussion"]["request_id"] != data["proposal"]["request_id"]):
        raise ValueError("Invalid dialectical preview")
    if (data["discussion"].get("source_only") is not True
            or data["discussion"].get("truth_verified") is not False
            or data["discussion"].get("model_called") is not False
            or data["discussion"].get("canonical_write") is not False
            or data["discussion"].get("persistent_write") is not False
            or data["proposal"].get("status") != "candidate_for_human_review"
            or data["proposal"].get("revision_allowed") is not False):
        raise ValueError("Invalid discussion authority")
    return data

def reflect_dialectical(upstream, payload):
    script = SCRIPT.with_name("dialectical-chat-reflect.cjs")
    try:
        result = subprocess.run(["node", str(script), str(Path(upstream).resolve())],
                                input=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                                capture_output=True, check=True, timeout=20)
    except subprocess.CalledProcessError as exc:
        raise ValueError("Invalid reflection") from exc
    if len(result.stdout) > 65536:
        raise ValueError("Reflection too large")
    data = json.loads(result.stdout)
    if (data.get("format") != "aha-dialectical-chat-reflection-v1"
            or data.get("mode") != "synthetic" or data.get("author") != "user_draft"
            or data.get("request_id") != payload.get("request_id")
            or any(data.get(k) is not False for k in ("model_called", "truth_verified",
                   "canonical_write", "persistent_write", "trigger_ingest", "semantic_value_verified"))):
        raise ValueError("Invalid reflection")
    return data

def encounter_dialectical(upstream, source_id):
    if source_id not in ("film-reading", "repeat-reading"):
        raise ValueError("Unknown synthetic reading source")
    script = SCRIPT.with_name("dialectical-knowledge-event.cjs")
    result = subprocess.run(["node", str(script), str(Path(upstream).resolve()), source_id],
                            capture_output=True, check=True, timeout=20)
    if len(result.stdout) > 65536:
        raise ValueError("Knowledge event too large")
    data = json.loads(result.stdout)
    if (data.get("format") != "aha-dialectical-knowledge-event-v1"
            or data.get("mode") != "synthetic" or data.get("reviewer") != "authored_demo"
            or data["event"]["source_id"] != source_id
            or data["event"]["origin"] != "approved_source"
            or data["event"]["type"] != "aha:ingested"
            or any(data.get(k) is not False for k in
                   ("model_called", "canonical_write", "persistent_write", "truth_verified"))):
        raise ValueError("Invalid knowledge event")
    return data


def conversation_preview(upstream, preview, mode, follow):
    """Present the existing synthetic bridge outputs in chat.

    Mode/follow are server-selected enums. No chat text, memory, or new source
    is sent into the bridge. The engine retains its authored-demo boundary.
    """
    if mode not in ("dialectical","cross_domain","repeat") or follow not in ("start","sources","limits","test"):
        raise ValueError("Unsupported insight dialogue")
    result = dict(status="dialogue",answer=None,evidence=[],dialogue={"insight_mode":mode},
                  canonical_write=False,truth_verified=False,persistent_write=False)
    panel = dict(mode="synthetic",review_required=True,model_called=False,
                 truth_verified=False,sections=[],sources=[])
    def section(label,text):
        if not isinstance(text,str) or not text.strip():
            raise ValueError("Invalid insight field")
        panel["sections"].append({"label":label,"text":text})
    def source(source_id,digest,quote,role):
        if not isinstance(quote,str) or not quote.strip():
            raise ValueError("Invalid synthetic source")
        row=dict(source_id=source_id,source_sha256=digest,quote=quote,role=role)
        if row not in panel["sources"]:
            panel["sources"].append(row)
    if mode in ("dialectical","repeat"):
        event = encounter_dialectical(upstream,"film-reading" if mode=="dialectical" else "repeat-reading")
        if mode=="repeat":
            if event["insight"] is not None:
                raise ValueError("Unexpected repeated-source proposal")
            section("Fiktiv gjentatt observasjon",event["event"]["source_text"])
            return {**result,"message":"Innsiktsmotoren registrerer ingen ny innsikt i dette demoeksemplet. Kilden gjentar et kjent mønster.",
                    "insight_dialogue":panel}
        d=validate_dialectical_preview(event["insight"])
        discussion=d["discussion"]
        proposal=d["proposal"]
        panel["request_id"]=proposal["request_id"]
        panel["relation"]=proposal["relation"]
        if follow=="start":
            section("Tidligere tolkning",discussion["prior"]["claim"])
            section("Ny tolkning fra den andre situasjonen",discussion["incoming"]["claim"])
            section("Forslag til videre forståelse",proposal["contribution"])
            section("Begrensning",proposal["uncertainty"])
            section("Åpent spørsmål",proposal["open_question"])
            message="Her er et forslag fra den eksisterende innsiktsbroen etter en syntetisk kildehendelse. Det er en tolkning, ikke et nytt faktum."
        elif follow=="sources":
            section("Hvorfor forslaget ble tatt opp",proposal["reason"])
            section("Begrensning",proposal["uncertainty"])
            message="Forslaget bygger på disse to fiktive situasjonene. Kildeutdragene er kontrollert; tolkningen er ikke bekreftet."
        elif follow=="limits":
            section("Begrensning",proposal["uncertainty"])
            section("Åpent spørsmål",proposal["open_question"])
            message="Dette er hva vi ennå ikke kan fastslå ut fra de fiktive situasjonene."
        else:
            section("Spørsmål til videre undersøkelse",proposal["open_question"])
            section("Begrensning",proposal["uncertainty"])
            message="Innsiktsforslaget åpner et spørsmål, men har ikke et eget verifisert forsøksopplegg."
        for side in (discussion["prior"],discussion["incoming"]):
            for ref in side["evidence"]:
                source(side["source_id"],side["source_sha256"],ref["quote"],ref["role"])
    else:
        if (preview.get("format")!="aha-chat-insight-demo-v1" or preview.get("mode")!="synthetic"
                or preview.get("canonical_write") is not False or preview.get("model_called") is not False
                or preview["audit"]["truth_verified"] is not False or preview["reasoning"]["truth"] is not None):
            raise ValueError("Invalid cross-domain preview")
        worksheet=preview["worksheet"]
        connection=worksheet["connection"]
        hypotheses=worksheet["hypotheses"]
        if not hypotheses or any(h["status"]!="unverified_hypothesis" or h["truth"] is not None for h in hypotheses):
            raise ValueError("Unexpected hypothesis state")
        panel["worksheet_sha256"]=worksheet["worksheet_sha256"]
        panel["relation"]=connection["relation"]
        panel["upstream_revision"]=worksheet["upstream_revision"]
        if follow=="start":
            section("Felles mønster",connection["left"]["insight"])
            for i,h in enumerate(hypotheses,1):
                section(f"Hypotese {i} – ikke bekreftet",h["claim"])
                section("Begrensning",h["limitations"])
            message="Innsiktsmotoren sammenligner et fiktivt filmteam og en fiktiv skole. Den identifiserer et delt mønster og to mulige forklaringer."
        elif follow=="sources":
            message="Her er de fiktive kildene og kildebegrensningene bak hypotesene. En ordrett kilde betyr ikke at hypotesen er sann."
        elif follow=="limits":
            for i,h in enumerate(hypotheses,1):
                section(f"Hypotese {i} – begrensning",h["limitations"])
                section("Funn som ville utfordret hypotesen",h["falsifier"])
            message="Begge hypotesene er uavklarte. Her er hva som mangler og hva som kunne utfordre dem."
        else:
            for i,h in enumerate(hypotheses,1):
                section(f"Hypotese {i} – testbar forventning",h["prediction"])
                section("Funn som ville utfordret hypotesen",h["falsifier"])
            for row in preview["reasoning"]["trace"]:
                if row.get("status")=="conditional_derivation":
                    section("Ubekreftet forutsetning",row["assumption"])
            message="Her er de registrerte testbare forventningene og forutsetningene fra demoen; ingen er bekreftet."
        for side in (connection["left"],connection["right"]):
            for ref in side["anchors"]:
                source(side["source_id"],side["source_sha256"],ref["quote"],ref["role"])
        for h in hypotheses:
            for ref in h["evidence"]:
                source(ref["source_id"],ref["source_sha256"],ref["quote"],ref["role"])
    return {**result,"message":message,"insight_dialogue":panel}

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
    data = json.loads(result.stdout)
    if (data.get("format") != "aha-dialectical-chat-demo-v1"
            or data.get("mode") != "synthetic" or data.get("reviewer") != "authored_demo"
            or any(data.get(k) is not False for k in
                   ("model_called", "truth_verified", "canonical_write", "persistent_write"))
            or data["proposal"]["semantic_value_verified"] is not False
            or data["discussion"]["trigger_ingest"] is not False
            or data["discussion"]["request_id"] != data["proposal"]["request_id"]):
        raise ValueError("Invalid dialectical preview")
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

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

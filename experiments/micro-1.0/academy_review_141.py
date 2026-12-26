"""Review the active local synthetic case without committing a revision."""
import argparse
import json
from pathlib import Path
import subprocess

from academy_memory_140 import operate

BRIDGE = Path(__file__).resolve().parents[1] / "insight-bridge" / "academy-memory.cjs"


def review(path):
    current = operate(path, "show")
    case = current["active"]
    if not case:
        raise ValueError("Velg en aktiv sak før vurdering.")
    parts = [{"kind": p["kind"], "event": p.get("event")} for p in case["parts"]]
    payload = dict(venue=case["venue"], parts=parts)
    proc = subprocess.run(["node", str(BRIDGE)], timeout=10, check=True,
                          input=json.dumps(payload), text=True, capture_output=True)
    report = json.loads(proc.stdout)
    if operate(path, "show")["revision"] != current["revision"]:
        raise ValueError("Saken er endret. Hent den på nytt.")
    return dict(report, revision=current["revision"], status=case["status"], parts=parts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path")
    print(json.dumps(review(parser.parse_args().path), ensure_ascii=False, indent=2))

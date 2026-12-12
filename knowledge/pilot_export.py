"""Local AHA JSONL export after independent inventory reconciliation."""
import argparse
import json
from pathlib import Path
from hashlib import sha256

from knowledge import normalize, split_for
from literature_intake import write_private
from pilot_decisions import reconcile

RESOURCES = {"speech": 85, "municipal": 60, "literature": 81}


def export(items, reviewed, *, confirm_public_content=False):
    reconcile(items, reviewed)
    if confirm_public_content is not True:
        raise ValueError("Public content confirmation required")
    lines = []
    seen = set()
    for review in reviewed:
        if review["decision"] != "accept":
            continue
        item = review["item"]
        source = item["source"]
        digest = sha256(item["text"].encode()).hexdigest()
        if digest != item["sha256"]:
            raise ValueError("Text digest mismatch")
        locator = json.dumps(item["locator"], ensure_ascii=False, sort_keys=True)
        key = source + ":" + sha256(locator.encode()).hexdigest()
        row = dict(id="pilot:" + key, kind="writing", language="nb",
                   title=source + " " + digest[:12], group_id=item["group"],
                   approved=True, public_content=True,
                   source=dict(url=f"https://www.nb.no/sprakbanken/ressurskatalog/oai-nb-no-sbr-{RESOURCES[source]}/",
                               revision="sha256:" + digest, reviewer=review["reviewer"],
                               rights=review["rights_basis"]),
                   origin=dict(passage_id=key, passage_sha256=digest),
                   content=dict(text=item["text"]))
        normalized = normalize(row)
        if split_for(normalized["group_id"]) != item["split"] or key in seen:
            raise ValueError("Changed split or repeated locator")
        seen.add(key)
        lines.append(json.dumps(row, ensure_ascii=False))
    if not lines:
        raise ValueError("No approved passages")
    return "\n".join(lines) + "\n"


def export_registered(items, revisions, registry, reviewed, *, confirm_public_content=False, today=None):
    from pilot_rights_registry import check_accepted
    items = list(items)
    check_accepted(items, revisions, registry, reviewed, today=today)
    return export(items, reviewed, confirm_public_content=confirm_public_content)


if __name__ == "__main__":
    from pilot_rights_registry import load_pilot
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("review", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--rights-register", type=Path, required=True)
    parser.add_argument("--confirm-public-content", action="store_true", required=True,
                        help="Confirm all accepted texts are cleared for public content use")
    args = parser.parse_args()
    items, revisions = load_pilot(args.folder)
    payload = export_registered(items, revisions,
                     json.loads(args.rights_register.read_text(encoding="utf-8")),
                     json.loads(args.review.read_text(encoding="utf-8")),
                     confirm_public_content=args.confirm_public_content)
    write_private(args.out, payload)
    print(json.dumps(dict(exported=payload.count("\n"), training_started=False)))

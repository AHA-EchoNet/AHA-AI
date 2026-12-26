"""Opt-in local, single-user cause history. No web or canonical writes."""
import argparse
import json
import os
from pathlib import Path
import secrets
import sqlite3
import sys
from contextlib import closing

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "knowledge"))
from academy_dialogue import respond
from academy_paragraph_133 import assess_text


def evaluate(state):
    reply = respond("Vis saker", state, None, None, None, None, None)
    return reply["message"]


def operate(path, action, revision=None, command=None):
    """Use a dedicated file per notebook. A stale writer must reload."""
    path = Path(path)
    if action not in {"show", "save", "erase"}:
        raise ValueError("Unknown operation")
    if action != "save" and not path.exists():
        raise FileNotFoundError(path)
    if not path.exists():
        os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    if not path.is_file() or path.is_symlink() or path.stat().st_mode & 0o077:
        raise ValueError("Use a private, regular file")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA secure_delete=ON")
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS academy140 "
                   "(id INTEGER PRIMARY KEY CHECK(id=1), rev TEXT, body TEXT)")
        row = db.execute("SELECT rev,body FROM academy140 WHERE id=1").fetchone()
        rev, state = (row[0], json.loads(row[1])) if row else ("new", {})
        if action != "show" and revision != rev:
            raise ValueError("Stale revision. Reload first.")
        if action == "erase":
            db.execute("DELETE FROM academy140")
            return {"erased": True}
        if not isinstance(state, dict) or set(state) - {"cause_text", "parked"}:
            raise ValueError("Invalid notebook")
        message = evaluate(state)
        if action == "save":
            if not isinstance(command, str) or len(command) > 1800:
                raise ValueError("Invalid command")
            op = command.strip().partition(":")[0].casefold()
            if op not in {"vurder tekst", "ny opplysning", "bytt sak", "avslutt årsakssak"}:
                raise ValueError("Only cause commands are supported")
            if op == "vurder tekst" and "cause_text" in state:
                if assess_text(command.partition(":")[2].strip())[0].get("venue") == assess_text(state["cause_text"])[0]["venue"]:
                    raise ValueError("Use Ny opplysning or close the case first")
            reply = respond(command, state, None, None, None, None, None)
            updated = reply["dialogue"]
            if set(updated) - {"cause_text", "parked"}:
                raise ValueError("Unexpected fields")
            evaluate(updated)
            message = reply["message"]
            if updated != state:
                rev = secrets.token_hex(16)
                db.execute("INSERT OR REPLACE INTO academy140 VALUES(1,?,?)",
                           (rev, json.dumps(updated, ensure_ascii=False)))
                state = updated
        active = assess_text(state["cause_text"])[0] if "cause_text" in state else None
        return dict(revision=rev, message=message, active=active, cases=evaluate(state),
                    truth_verified=False, canonical_write=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path")
    parser.add_argument("action", choices=["show", "save", "erase"])
    parser.add_argument("revision", nargs="?")
    args = parser.parse_args()
    command = sys.stdin.readline(1801) if args.action == "save" else None
    print(json.dumps(operate(args.path, args.action, args.revision, command),
                     ensure_ascii=False, indent=2))

"""10.7. Durable local detection for a single immutable review context."""
import json
import os
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from copy import deepcopy
from pathlib import Path
from threading import Event

import academy_evidence_reasoning as evidence
import academy_evidence_revision as revision
from academy_revision_detection import detect
from pilot_rights_registry import fingerprint


class ReviewQueue:
    def __init__(self, path, ledger, journals=()):
        self._ledger, self._journals = deepcopy((ledger, journals))
        # Validate every journal and reject competing snapshots even on an idle queue.
        detect(self._ledger, evidence.source("queue", "validation", "x"), self._journals)
        self._receipts = [revision.replay(self._ledger, j)[1] for j in self._journals]
        self._context = fingerprint(["10.7", ledger["head"], sorted(j["head"] for j in journals)])
        self._wake = Event()
        self._path = Path(path).absolute()
        try:
            os.close(os.open(self._path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        except FileExistsError:
            if self._path.is_symlink() or not self._path.is_file():
                raise ValueError("Expected a private regular database file")
        with self._transaction(initializing=True) as db:
            db.execute("CREATE TABLE IF NOT EXISTS context (id TEXT PRIMARY KEY, streak INTEGER)")
            row = db.execute("SELECT id FROM context").fetchone()
            if row is None:
                db.execute("INSERT INTO context VALUES (?, 0)", (self._context,))
            elif row[0] != self._context:
                raise ValueError("Use a separate file for a changed review context")
            db.execute("""CREATE TABLE IF NOT EXISTS events (
                seq INTEGER PRIMARY KEY, id TEXT UNIQUE, source TEXT, priority INTEGER,
                state TEXT DEFAULT 'pending', result TEXT)""")
            db.execute("CREATE INDEX IF NOT EXISTS ready ON events(state, priority, seq)")

    @contextmanager
    def _transaction(self, initializing=False):
        with closing(sqlite3.connect(self._path, timeout=15)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if not initializing:
                self._check_context(db)
            yield db

    def _check_context(self, db):
        if db.execute("SELECT id FROM context").fetchall() != [(self._context,)]:
            raise ValueError("Review context changed")

    def _priority(self, source):
        try:
            records = evidence.parse(source)
        except ValueError:
            return 2
        priority = 2
        for record in records:
            if record["kind"] != "observation":
                continue
            for receipt in self._receipts:
                if record["claim"] != receipt["claim"]:
                    continue
                opposite = "support_origins" if record["polarity"] == "challenge" else "challenge_origins"
                if receipt[opposite]:
                    return 0
                priority = 1
        return priority

    def submit(self, source):
        source = deepcopy(source)
        evidence.validate_source(source)
        with self._transaction() as db:
            inserted = db.execute("""INSERT INTO events(id,source,priority) VALUES (?,?,?)
                ON CONFLICT(id) DO NOTHING""",
                (source["id"], json.dumps(source), self._priority(source))).rowcount
        if inserted:
            self._wake.set()
        return bool(inserted)

    def process_one(self):
        """Commit a result and completion together. A crash rolls both back."""
        with self._transaction() as db:
            streak, = db.execute("SELECT streak FROM context").fetchone()
            order = "seq" if streak >= 8 else "priority, seq"
            row = db.execute("SELECT id,source FROM events WHERE state='pending' ORDER BY "
                             + order + " LIMIT 1").fetchone()
            if not row:
                return None
            key, raw = row
            try:
                item = json.loads(raw)
                if not isinstance(item, dict) or item.get("id") != key:
                    raise ValueError("Source identity changed")
                result = detect(self._ledger, item, self._journals)
                state = "done"
            except ValueError:
                state, result = "rejected", {"reason": "invalid_input"}
            db.execute("UPDATE events SET state=?, result=? WHERE id=?",
                       (state, json.dumps(result), key))
            waiting = db.execute("SELECT 1 FROM events WHERE state='pending' LIMIT 1").fetchone()
            db.execute("UPDATE context SET streak=?", (0 if not waiting or streak >= 8 else streak + 1,))
            return key

    def read(self, key):
        with closing(sqlite3.connect(self._path)) as db:
            self._check_context(db)
            row = db.execute("SELECT state,result FROM events WHERE id=?", (key,)).fetchone()
        if not row:
            raise KeyError(key)
        return row[0], json.loads(row[1]) if row[1] else None

    @contextmanager
    def background(self):
        """Run while the application holds this context. Stop after the current item."""
        stop = Event()

        def run():
            while not stop.is_set():
                self._wake.clear()
                if self.process_one() is None:
                    self._wake.wait(1)

        with ThreadPoolExecutor(max_workers=1) as pool:
            worker = pool.submit(run)
            try:
                yield worker
            finally:
                stop.set()
                self._wake.set()
                worker.result()

    def timeline(self, *, through=None):
        """Rebuild a consistent preview in submission order, stopping at the first gap."""
        from academy_review_timeline import summarize

        if through is not None and (type(through) is not int or through < 0):
            raise ValueError("Expected a nonnegative sequence number")
        with closing(sqlite3.connect(self._path)) as db:
            db.execute("BEGIN")
            self._check_context(db)
            latest = db.execute("SELECT coalesce(max(seq),0) FROM events").fetchone()[0]
            if through is not None and through > latest:
                raise ValueError("Unknown sequence number")
            end = latest if through is None else through
            rows = db.execute("SELECT seq,id,state,source FROM events WHERE seq<=? ORDER BY seq",
                              (end,))
            snapshot = []
            for row in rows:
                snapshot.append(row)
                if row[2] == "pending":
                    break
        return summarize(self._ledger, self._journals, self._context, snapshot, end)

    def explain(self, annotations=(), *, through=None):
        """Compare declared observation contexts against a fresh timeline snapshot."""
        from academy_review_explanations import explain
        return explain(self._ledger, self.timeline(through=through), annotations)

    def hypothesize(self, annotations=(), *, through=None):
        """Derive testable patterns from a fresh local explanation report."""
        from academy_review_hypotheses import generate
        return generate(self.explain(annotations, through=through))

    def hypothesis_history(self):
        """Return validated local checkpoints, oldest first."""
        from academy_hypothesis_history import read
        with self._transaction() as db:
            return read(db, self._context)

    def checkpoint(self, annotations=(), *, through=None, expected_head):
        """Append one reproducible assessment without changing canonical memory."""
        from academy_hypothesis_history import save
        return save(self, annotations, through, expected_head)

    def verify_hypotheses(self, *, expected_head):
        """Recompute saved checkpoints against an independently retained head."""
        from academy_hypothesis_history import verify
        return verify(self, expected_head)

    def review_mistakes(self, *, expected_head):
        """Review the exact snapshot reconstructed from local evidence."""
        from academy_hypothesis_history import verified_history
        from academy_hypothesis_review import analyze
        return analyze(verified_history(self, expected_head))

    def plan_hypothesis_checks(self, *, expected_head):
        """Prioritize checks for the latest verified checkpoint."""
        from academy_hypothesis_history import verified_history
        from academy_review_feedback import plan
        return plan(verified_history(self, expected_head))

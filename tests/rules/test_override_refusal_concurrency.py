"""Override decisions are immutable and mutually exclusive across connections."""

import shutil
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event

import pytest

from los.db import schema
from los.db.connection import connect
from los.errors import ControlError
from los.rules.determinations import UnknownOverride, approve_override, effective_outcome, refuse_override
from tests.rules.test_determinations import _store


def test_override_schema_upgrade_preserves_existing_history(tmp_path, monkeypatch, catalog, clock):
    old_schema = tmp_path / "old_schema"
    old_schema.mkdir()
    current_schema = schema.SCHEMA_DIR
    for file in current_schema.glob("*.sql"):
        if file.name != "51_override_refusal.sql":
            shutil.copyfile(file, old_schema / file.name)
    db = connect(":memory:")
    monkeypatch.setattr(schema, "SCHEMA_DIR", old_schema)
    schema.init_db(db, catalog)
    determination = _store(db, clock, outcome="indeterminate")
    for reviewer in ("reviewer", None):
        db.execute(
            "INSERT INTO determination_override (determination_id,outcome,reason,requested_by,approved_by) "
            "VALUES (?, 'consumer', 'historic request', 'requester', ?)",
            (determination, reviewer),
        )
    before_decision = tuple(
        db.execute("SELECT * FROM determination WHERE determination_id = ?", (determination,)).fetchone()
    )
    before_requests = [tuple(row) for row in db.execute("SELECT * FROM determination_override ORDER BY override_id")]
    monkeypatch.setattr(schema, "SCHEMA_DIR", current_schema)
    schema.init_db(db, catalog)
    assert (
        tuple(db.execute("SELECT * FROM determination WHERE determination_id = ?", (determination,)).fetchone())
        == before_decision
    )
    assert [
        tuple(row) for row in db.execute("SELECT * FROM determination_override ORDER BY override_id")
    ] == before_requests
    assert db.execute("SELECT count(*) FROM determination_override_refusal").fetchone()[0] == 0
    pending = before_requests[1][0]
    assert refuse_override(db, pending, "reviewer", "Review complete.", clock) == determination
    db.close()


def test_override_refusal_preserves_determination_and_rejects_replay(conn, clock):
    determination = _store(conn, clock, outcome="indeterminate")
    conn.execute(
        "INSERT INTO determination_override (determination_id,outcome,reason,requested_by) "
        "VALUES (?, 'consumer', 'reason', 'requester')",
        (determination,),
    )
    override_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    with pytest.raises(ControlError):
        refuse_override(conn, override_id, "requester", "reason", clock)
    with pytest.raises(ControlError):
        refuse_override(conn, override_id, "reviewer", "  ", clock)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO determination_override_refusal VALUES (?, 'requester', '2027-01-01', 'reason')", (override_id,)
        )
    assert refuse_override(conn, override_id, "reviewer", "declined", clock) == determination
    with pytest.raises(ControlError):
        approve_override(conn, override_id, "other", "authority", clock)
    with pytest.raises(ControlError):
        refuse_override(conn, override_id, "other", "again", clock)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("DELETE FROM determination_override_refusal WHERE override_id = ?", (override_id,))
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT OR REPLACE INTO determination_override_refusal VALUES (?, 'other', '2027-01-01', 'changed')",
            (override_id,),
        )
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT OR REPLACE INTO determination_override "
            "(override_id, determination_id, outcome, reason, requested_by) VALUES (?, ?, 'consumer', 'x', 'u')",
            (override_id, determination),
        )
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE determination_override SET approved_by = 'other' WHERE override_id = ?", (override_id,))
    assert (
        conn.execute("SELECT outcome FROM determination WHERE determination_id = ?", (determination,)).fetchone()[0]
        == "indeterminate"
    )
    assert effective_outcome(conn, "AR-01", "CR1") == "indeterminate"
    with pytest.raises(UnknownOverride):
        refuse_override(conn, 99999, "reviewer", "reason", clock)


@pytest.mark.parametrize("first", ["approve", "refuse"])
def test_override_race_has_one_winner_and_controlled_loser(tmp_path, clock, first):
    path = tmp_path / "race.sqlite3"
    conn = sqlite3.connect(path, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute(
        "CREATE TABLE determination_override (override_id INTEGER PRIMARY KEY, determination_id INTEGER, "
        "outcome TEXT, reason TEXT, requested_by TEXT, approved_by TEXT, authority TEXT, approved_at TEXT)"
    )
    conn.executescript((Path(__file__).resolve().parents[2] / "src/los/db/schema/51_override_refusal.sql").read_text())
    conn.execute("INSERT INTO determination_override VALUES (1, 7, 'consumer', 'request', 'u1', NULL, NULL, NULL)")
    conn.close()
    locked, competing = Event(), Event()

    def decide(kind, wins):
        db = sqlite3.connect(path, isolation_level=None, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            if wins:
                db.execute("BEGIN IMMEDIATE")
                result = (
                    approve_override(db, 1, "u2", "authority", clock)
                    if kind == "approve"
                    else refuse_override(db, 1, "u2", "reason", clock)
                )
                locked.set()
                assert competing.wait(3)
                db.commit()
                return result
            assert locked.wait(3)
            competing.set()
            with pytest.raises(ControlError):
                if kind == "approve":
                    approve_override(db, 1, "u3", "authority", clock)
                else:
                    refuse_override(db, 1, "u3", "reason", clock)
            return "refused"
        finally:
            db.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        winner = pool.submit(decide, first, True)
        loser = pool.submit(decide, "refuse" if first == "approve" else "approve", False)
        assert winner.result() == 7 and loser.result() == "refused"
    db = sqlite3.connect(path)
    assert (
        db.execute("SELECT approved_by IS NOT NULL FROM determination_override").fetchone()[0]
        + db.execute("SELECT count(*) FROM determination_override_refusal").fetchone()[0]
        == 1
    )


def test_override_busy_is_retryable_and_does_not_claim_a_decision(tmp_path, clock):
    path = tmp_path / "busy.sqlite3"
    first = sqlite3.connect(path, isolation_level=None)
    first.row_factory = sqlite3.Row
    first.execute(
        "CREATE TABLE determination_override (override_id INTEGER PRIMARY KEY, determination_id INTEGER, "
        "outcome TEXT, reason TEXT, requested_by TEXT, approved_by TEXT, authority TEXT, approved_at TEXT)"
    )
    first.executescript((Path(__file__).resolve().parents[2] / "src/los/db/schema/51_override_refusal.sql").read_text())
    first.execute("INSERT INTO determination_override VALUES (1, 7, 'consumer', 'request', 'u1', NULL, NULL, NULL)")
    first.execute("BEGIN IMMEDIATE")
    second = sqlite3.connect(path, isolation_level=None, timeout=0)
    second.row_factory = sqlite3.Row
    with pytest.raises(ControlError, match="Retry the whole operation"):
        refuse_override(second, 1, "u2", "reason", clock)
    first.rollback()
    assert refuse_override(second, 1, "u2", "reason", clock) == 7
    second.close()
    first.close()

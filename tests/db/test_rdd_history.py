import json
import sqlite3

import pytest

import los.rules  # noqa: F401
from los.db.schema import init_db
from los.reports.lineage import lineage, snapshot_release_history
from los.rules import determinations
from los.rules.base import Result, RuleContext


def test_determination_capture_is_immutable_and_restart_safe(rt, catalog):
    ctx = RuleContext.for_test()
    identifier = determinations.store(rt.conn, "AR-01", "CR1", Result("consumer"), ctx, rt.clock)
    row = rt.conn.execute(
        "SELECT * FROM rdd_determination_history WHERE determination_id = ?", (identifier,)
    ).fetchone()
    assert row["status"] == "matched"
    assert json.loads(row["reads_json"]) == []
    with pytest.raises(sqlite3.IntegrityError):
        rt.conn.execute("DELETE FROM rdd_determination_history WHERE determination_id = ?", (identifier,))
    with pytest.raises(sqlite3.IntegrityError):
        rt.conn.execute(
            "INSERT OR REPLACE INTO rdd_determination_history VALUES (?, ?, ?, ?)",
            (identifier, row["bundle_id"], "[]", "matched"),
        )
    init_db(rt.conn, catalog)
    assert rt.conn.execute("SELECT count(*) FROM rdd_determination_history").fetchone()[0] == 1


def test_snapshot_capture_and_rollback(rt):
    identifier = determinations.store(rt.conn, "AR-01", "CR1", Result("consumer"), RuleContext.for_test(), rt.clock)
    content = json.dumps({"determinations": [{"determination_id": identifier}]})
    rt.conn.execute("BEGIN")
    rt.conn.execute("INSERT INTO origination_snapshot VALUES (?, ?, ?, ?)", ("loan1", "now", "staff", content))
    assert snapshot_release_history(rt, "loan1")["determinations"][0]["determination_id"] == identifier
    rt.conn.execute("ROLLBACK")
    assert snapshot_release_history(rt, "loan1")["status"] == "unavailable"
    rt.conn.execute("INSERT INTO origination_snapshot VALUES (?, ?, ?, ?)", ("loan1", "now", "staff", content))
    assert snapshot_release_history(rt, "loan1")["determinations"][0]["status"] == "matched"
    rt.conn.execute("INSERT INTO origination_snapshot VALUES (?, ?, ?, ?)", ("empty", "now", "staff", "{}"))
    empty = snapshot_release_history(rt, "empty")
    assert empty["bundle_id"] == rt.conn.execute("SELECT bundle_id FROM rdd_binding").fetchone()[0]
    assert empty["determinations"] == []


def test_legacy_rows_remain_readable_without_fabricated_history(rt, catalog):
    rt.conn.execute("DROP TRIGGER rdd_snapshot_capture")
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, evaluated_at) "
        "VALUES ('AR-01', '1', 'credit_request', 'old', 'consumer', '2026-01-01')"
    )
    identifier = rt.conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    content = json.dumps({"determinations": [{"determination_id": identifier}]})
    rt.conn.execute("INSERT INTO origination_snapshot VALUES (?, ?, ?, ?)", ("old-loan", "then", "staff", content))
    init_db(rt.conn, catalog)
    assert lineage(rt, identifier).release_history["status"] == "unavailable"
    assert snapshot_release_history(rt, "old-loan")["status"] == "unavailable"
    assert rt.conn.execute("SELECT content FROM origination_snapshot WHERE loan_id='old-loan'").fetchone()[0] == content
